"""
Device router - register and manage Android devices
"""
import hashlib
import secrets
import string
from datetime import datetime, timedelta, timezone
from typing import Optional
from uuid import uuid4

from fastapi import APIRouter, Depends, HTTPException, Request
from sqlalchemy import select, func
from sqlalchemy.orm import selectinload
from sqlalchemy.ext.asyncio import AsyncSession

from ..database import get_db
from ..dependencies import get_current_user, verify_device_token
from ..models.device import Device
from ..models.employee import Employee
from ..models.user import User
from ..schemas.common import PaginatedResponse
from ..schemas.device import (
    DeviceRegisterRequest,
    DeviceRegisterResponse,
    DeviceRegistrationCodeRequest,
    DeviceRegistrationCodeResponse,
    DeviceResponse,
    DeviceUpdateRequest,
)
from ..services import audit as audit_svc
from ..utils.auth import create_device_token

router = APIRouter()

# Persistent in-process registration code store
# In production use Redis; for tests this module-level dict persists across requests
_pending_codes: dict = {}

_CODE_ALPHABET = string.ascii_uppercase + string.digits


def _generate_code(length: int = 8) -> str:
    return "".join(secrets.choice(_CODE_ALPHABET) for _ in range(length))


def _require_admin(user: User) -> None:
    if user.role not in ("super_admin", "org_admin", "org_manager"):
        raise HTTPException(status_code=403, detail="Admin role required")


def _device_to_response(device: Device, employee_name: Optional[str] = None) -> DeviceResponse:
    r = DeviceResponse.model_validate(device)
    r.employee_name = employee_name
    return r


# ─── Admin: generate one-time registration code ───────────────────────────────

@router.post("/registration-code", response_model=DeviceRegistrationCodeResponse)
async def generate_registration_code(
    body: DeviceRegistrationCodeRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    _require_admin(current_user)

    result = await db.execute(
        select(Employee)
        .options(selectinload(Employee.user))
        .where(
            Employee.id == body.employee_id,
            Employee.org_id == current_user.org_id,
        )
    )
    employee: Optional[Employee] = result.scalar_one_or_none()
    if not employee:
        raise HTTPException(status_code=404, detail="Employee not found")

    code = _generate_code()
    expires_at = datetime.now(timezone.utc) + timedelta(hours=24)

    _pending_codes[code] = {
        "org_id": str(current_user.org_id),
        "employee_id": str(body.employee_id),
        "device_name": body.device_name,
        "expires_at": expires_at,
    }

    employee_name = employee.user.full_name if employee.user else "Unknown"
    return DeviceRegistrationCodeResponse(
        registration_code=code,
        expires_at=expires_at,
        employee_id=body.employee_id,
        employee_name=employee_name,
    )


# ─── Admin: list / get / update / revoke ──────────────────────────────────────

@router.get("/", response_model=PaginatedResponse[DeviceResponse])
async def list_devices(
    page: int = 1,
    page_size: int = 20,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    if current_user.role not in ("super_admin", "org_admin", "org_manager", "org_viewer"):
        raise HTTPException(status_code=403, detail="Insufficient permissions")

    offset = (page - 1) * page_size
    total = (await db.execute(
        select(func.count(Device.id)).where(Device.org_id == current_user.org_id)
    )).scalar_one()

    result = await db.execute(
        select(Device)
        .options(selectinload(Device.employee).selectinload(Employee.user))
        .where(Device.org_id == current_user.org_id)
        .order_by(Device.created_at.desc())
        .offset(offset)
        .limit(page_size)
    )
    devices = result.scalars().all()

    items = []
    for d in devices:
        name = None
        if d.employee and d.employee.user:
            name = d.employee.user.full_name
        items.append(_device_to_response(d, name))

    return PaginatedResponse(
        items=items, total=total, page=page, page_size=page_size,
        has_next=(offset + page_size) < total, has_prev=page > 1,
    )


@router.get("/{device_id}", response_model=DeviceResponse)
async def get_device(
    device_id: str,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(
        select(Device)
        .options(selectinload(Device.employee).selectinload(Employee.user))
        .where(Device.id == device_id, Device.org_id == current_user.org_id)
    )
    device = result.scalar_one_or_none()
    if not device:
        raise HTTPException(status_code=404, detail="Device not found")
    name = device.employee.user.full_name if device.employee and device.employee.user else None
    return _device_to_response(device, name)


@router.patch("/{device_id}", response_model=DeviceResponse)
async def update_device(
    device_id: str,
    body: DeviceUpdateRequest,
    request: Request,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    _require_admin(current_user)
    result = await db.execute(
        select(Device).where(Device.id == device_id, Device.org_id == current_user.org_id)
    )
    device = result.scalar_one_or_none()
    if not device:
        raise HTTPException(status_code=404, detail="Device not found")

    for field, value in body.model_dump(exclude_unset=True).items():
        setattr(device, field, value)

    await audit_svc.log(
        db, "device.update", org_id=current_user.org_id, user_id=current_user.id,
        resource_type="device", resource_id=device.id,
        ip_address=request.client.host if request.client else None,
    )
    await db.commit()
    await db.refresh(device)
    return _device_to_response(device)


@router.delete("/{device_id}", status_code=204)
async def revoke_device(
    device_id: str,
    request: Request,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    _require_admin(current_user)
    result = await db.execute(
        select(Device).where(Device.id == device_id, Device.org_id == current_user.org_id)
    )
    device = result.scalar_one_or_none()
    if not device:
        raise HTTPException(status_code=404, detail="Device not found")

    device.is_active = False
    await audit_svc.log(
        db, "device.revoke", org_id=current_user.org_id, user_id=current_user.id,
        resource_type="device", resource_id=device.id,
        ip_address=request.client.host if request.client else None,
        details={"device_name": device.device_name},
    )
    await db.commit()


# ─── Android app: self-registration ──────────────────────────────────────────

@router.post("/register", response_model=DeviceRegisterResponse, status_code=201)
async def register_device(
    body: DeviceRegisterRequest,
    request: Request,
    db: AsyncSession = Depends(get_db),
):
    code_info = _pending_codes.get(body.registration_code)
    if not code_info:
        raise HTTPException(status_code=400, detail="Invalid registration code")

    if datetime.now(timezone.utc) > code_info["expires_at"]:
        del _pending_codes[body.registration_code]
        raise HTTPException(status_code=400, detail="Registration code has expired")

    existing = await db.execute(
        select(Device).where(Device.device_id == body.device_id)
    )
    if existing.scalar_one_or_none():
        raise HTTPException(status_code=409, detail="Device already registered")

    org_id = code_info["org_id"]
    employee_id = code_info["employee_id"]

    device_token = create_device_token(device_id=body.device_id, org_id=org_id)
    token_hash = hashlib.sha256(device_token.encode()).hexdigest()

    device = Device(
        id=uuid4(),
        org_id=org_id,
        employee_id=employee_id,
        device_id=body.device_id,
        device_name=body.device_name,
        manufacturer=body.manufacturer,
        model=body.model,
        android_version=body.android_version,
        app_version=body.app_version,
        auth_token_hash=token_hash,
        is_active=True,
        last_seen_at=datetime.now(timezone.utc),
    )
    db.add(device)

    await audit_svc.log(
        db, "device.register", org_id=org_id, resource_type="device",
        ip_address=request.client.host if request.client else None,
        details={"device_id": body.device_id, "device_name": body.device_name},
    )
    await db.commit()
    await db.refresh(device)

    del _pending_codes[body.registration_code]

    return DeviceRegisterResponse(
        device_id=device.device_id,
        device_db_id=device.id,
        device_token=device_token,
        org_id=device.org_id,
        employee_id=device.employee_id,
    )
