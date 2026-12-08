"""
Admin router - audit logs, system stats, retention policy management
"""
from uuid import uuid4
from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import select, func, and_
from sqlalchemy.ext.asyncio import AsyncSession

from ..database import get_db
from ..dependencies import get_current_user
from ..models.audit_log import AuditLog
from ..models.device import Device
from ..models.employee import Employee
from ..models.recording import Recording, RecordingUpload, UploadStatus
from ..models.retention_policy import RetentionPolicy
from ..models.user import User, UserRole
from ..schemas.audit import AuditLogResponse
from ..schemas.common import PaginatedResponse
from ..services.retention import enforce_retention

router = APIRouter()


def _require_admin(user: User) -> None:
    if user.role not in (UserRole.SUPER_ADMIN, UserRole.ORG_ADMIN):
        raise HTTPException(status_code=403, detail="Admin role required")


# ─── Audit Logs ───────────────────────────────────────────────────────────────

@router.get("/audit-logs", response_model=PaginatedResponse[AuditLogResponse])
async def list_audit_logs(
    action: str | None = None,
    resource_type: str | None = None,
    user_id: str | None = None,
    date_from: datetime | None = None,
    date_to: datetime | None = None,
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=50, ge=1, le=200),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    _require_admin(current_user)

    filters = [AuditLog.org_id == current_user.org_id]
    if action:
        filters.append(AuditLog.action == action)
    if resource_type:
        filters.append(AuditLog.resource_type == resource_type)
    if user_id:
        filters.append(AuditLog.user_id == user_id)
    if date_from:
        filters.append(AuditLog.timestamp >= date_from)
    if date_to:
        filters.append(AuditLog.timestamp <= date_to)

    total = (await db.execute(
        select(func.count(AuditLog.id)).where(and_(*filters))
    )).scalar_one()

    offset = (page - 1) * page_size
    result = await db.execute(
        select(AuditLog)
        .where(and_(*filters))
        .order_by(AuditLog.timestamp.desc())
        .offset(offset)
        .limit(page_size)
    )
    logs = result.scalars().all()

    items = []
    for log in logs:
        entry = AuditLogResponse.model_validate(log)
        if log.user:
            entry.user_email = log.user.email
        items.append(entry)

    return PaginatedResponse(
        items=items,
        total=total,
        page=page,
        page_size=page_size,
        has_next=(offset + page_size) < total,
        has_prev=page > 1,
    )


# ─── System Stats ─────────────────────────────────────────────────────────────

@router.get("/stats")
async def get_system_stats(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    _require_admin(current_user)
    org_id = current_user.org_id

    employees = (await db.execute(
        select(func.count(Employee.id)).where(Employee.org_id == org_id)
    )).scalar_one()

    devices = (await db.execute(
        select(func.count(Device.id)).where(
            Device.org_id == org_id,
            Device.is_active == True,  # noqa: E712
        )
    )).scalar_one()

    recordings = (await db.execute(
        select(func.count(Recording.id)).where(
            Recording.org_id == org_id,
            Recording.deleted_at == None,  # noqa: E711
        )
    )).scalar_one()

    pending_uploads = (await db.execute(
        select(func.count(RecordingUpload.id))
        .join(Recording)
        .where(
            Recording.org_id == org_id,
            RecordingUpload.status.in_([
                UploadStatus.PENDING, UploadStatus.IN_PROGRESS, UploadStatus.RETRYING
            ]),
        )
    )).scalar_one()

    failed_uploads = (await db.execute(
        select(func.count(RecordingUpload.id))
        .join(Recording)
        .where(
            Recording.org_id == org_id,
            RecordingUpload.status == UploadStatus.FAILED,
        )
    )).scalar_one()

    return {
        "total_employees": employees,
        "active_devices": devices,
        "total_recordings": recordings,
        "pending_uploads": pending_uploads,
        "failed_uploads": failed_uploads,
    }


# ─── Retention Policy ─────────────────────────────────────────────────────────

@router.get("/retention-policy")
async def get_retention_policy(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    _require_admin(current_user)
    result = await db.execute(
        select(RetentionPolicy).where(RetentionPolicy.org_id == current_user.org_id)
    )
    policy = result.scalar_one_or_none()
    if not policy:
        return {"retention_days": 90, "auto_delete_enabled": False, "grace_period_days": 7}
    return {
        "id": str(policy.id),
        "retention_days": policy.retention_days,
        "auto_delete_enabled": policy.auto_delete_enabled,
        "grace_period_days": policy.grace_period_days,
    }


@router.put("/retention-policy")
async def upsert_retention_policy(
    retention_days: int = Query(..., ge=1, le=3650),
    auto_delete_enabled: bool = True,
    grace_period_days: int = Query(default=7, ge=0, le=90),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    _require_admin(current_user)
    result = await db.execute(
        select(RetentionPolicy).where(RetentionPolicy.org_id == current_user.org_id)
    )
    policy = result.scalar_one_or_none()
    if policy:
        policy.retention_days = retention_days
        policy.auto_delete_enabled = auto_delete_enabled
        policy.grace_period_days = grace_period_days
    else:
        policy = RetentionPolicy(
            id=uuid4(),
            org_id=current_user.org_id,
            retention_days=retention_days,
            auto_delete_enabled=auto_delete_enabled,
            grace_period_days=grace_period_days,
        )
        db.add(policy)
    await db.commit()
    return {"message": "Retention policy updated", "retention_days": retention_days}


@router.post("/retention-policy/enforce")
async def trigger_retention_enforcement(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Manually trigger retention sweep (normally runs on a schedule)."""
    _require_admin(current_user)
    deleted = await enforce_retention(db)
    return {"message": f"Retention sweep complete. Permanently deleted: {deleted} recording(s)."}
