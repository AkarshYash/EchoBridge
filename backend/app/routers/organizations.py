"""
Organization router - view and update organization settings
"""
from fastapi import APIRouter, Depends, HTTPException, Request
from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession

from ..database import get_db
from ..dependencies import get_current_user
from ..models.device import Device
from ..models.employee import Employee
from ..models.organization import Organization
from ..models.recording import Recording, RecordingUpload, UploadStatus
from ..models.retention_policy import RetentionPolicy
from ..models.user import User, UserRole
from ..schemas.organization import (
    OrganizationResponse,
    OrganizationStatsResponse,
    OrganizationUpdateRequest,
)
from ..services import audit as audit_svc

router = APIRouter()


def _get_org_or_404(org_id: str, current_user: User) -> None:
    if str(current_user.org_id) != str(org_id) and current_user.role != UserRole.SUPER_ADMIN:
        raise HTTPException(status_code=403, detail="Access denied")


@router.get("/{org_id}", response_model=OrganizationResponse)
async def get_organization(
    org_id: str,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    _get_org_or_404(org_id, current_user)
    result = await db.execute(select(Organization).where(Organization.id == org_id))
    org = result.scalar_one_or_none()
    if not org:
        raise HTTPException(status_code=404, detail="Organization not found")
    return OrganizationResponse.model_validate(org)


@router.patch("/{org_id}", response_model=OrganizationResponse)
async def update_organization(
    org_id: str,
    body: OrganizationUpdateRequest,
    request: Request,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    if current_user.role not in (UserRole.SUPER_ADMIN, UserRole.ORG_ADMIN):
        raise HTTPException(status_code=403, detail="Admin role required")
    _get_org_or_404(org_id, current_user)

    result = await db.execute(select(Organization).where(Organization.id == org_id))
    org = result.scalar_one_or_none()
    if not org:
        raise HTTPException(status_code=404, detail="Organization not found")

    for field, value in body.model_dump(exclude_unset=True).items():
        setattr(org, field, value)

    await audit_svc.log(
        db, "org.update",
        org_id=org.id,
        user_id=current_user.id,
        resource_type="organization",
        resource_id=org.id,
        ip_address=request.client.host if request.client else None,
    )
    await db.commit()
    await db.refresh(org)
    return OrganizationResponse.model_validate(org)


@router.get("/{org_id}/stats", response_model=OrganizationStatsResponse)
async def get_organization_stats(
    org_id: str,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    _get_org_or_404(org_id, current_user)

    # Count employees
    emp_count = (await db.execute(
        select(func.count(Employee.id)).where(Employee.org_id == org_id)
    )).scalar_one()

    # Count devices
    device_rows = (await db.execute(
        select(Device.is_active).where(Device.org_id == org_id)
    )).all()
    total_devices = len(device_rows)
    active_devices = sum(1 for d in device_rows if d[0])

    # Count recordings and total size
    rec_rows = (await db.execute(
        select(Recording.file_size).where(
            Recording.org_id == org_id,
            Recording.deleted_at == None,  # noqa: E711
        )
    )).all()
    total_recordings = len(rec_rows)
    total_size_bytes = sum(r[0] for r in rec_rows)
    total_size_gb = total_size_bytes / (1024 ** 3)

    # Count pending/failed uploads
    upload_rows = (await db.execute(
        select(RecordingUpload.status)
        .join(Recording, RecordingUpload.recording_id == Recording.id)
        .where(Recording.org_id == org_id)
    )).all()
    pending = sum(1 for r in upload_rows if r[0] in (UploadStatus.PENDING, UploadStatus.IN_PROGRESS, UploadStatus.RETRYING))
    failed = sum(1 for r in upload_rows if r[0] == UploadStatus.FAILED)

    # Org storage limit
    org_result = await db.execute(select(Organization).where(Organization.id == org_id))
    org = org_result.scalar_one_or_none()
    max_gb = org.max_storage_gb if org else 100
    storage_pct = round((total_size_gb / max_gb) * 100, 1) if max_gb else 0.0

    return OrganizationStatsResponse(
        org_id=org_id,
        total_employees=emp_count,
        total_devices=total_devices,
        active_devices=active_devices,
        total_recordings=total_recordings,
        total_recordings_size_gb=round(total_size_gb, 3),
        pending_uploads=pending,
        failed_uploads=failed,
        storage_used_percent=storage_pct,
    )
