"""
Employee router
"""
from uuid import uuid4

from fastapi import APIRouter, Depends, HTTPException, Request
from sqlalchemy import select, func
from sqlalchemy.orm import selectinload
from sqlalchemy.ext.asyncio import AsyncSession

from ..database import get_db
from ..dependencies import get_current_user
from ..models.employee import Employee
from ..models.user import User
from ..schemas.common import PaginatedResponse
from ..schemas.employee import EmployeeCreateRequest, EmployeeUpdateRequest, EmployeeResponse
from ..services import audit as audit_svc
from ..utils.auth import hash_password

router = APIRouter()


def _require_admin(user: User) -> None:
    if user.role not in ("super_admin", "org_admin", "org_manager"):
        raise HTTPException(status_code=403, detail="Insufficient permissions")


def _to_response(emp: Employee) -> EmployeeResponse:
    r = EmployeeResponse.model_validate(emp)
    if emp.user:
        r.full_name = emp.user.full_name
        r.email = emp.user.email
    return r


@router.post("/", response_model=EmployeeResponse, status_code=201)
async def create_employee(
    body: EmployeeCreateRequest,
    request: Request,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    _require_admin(current_user)

    emp = Employee(
        id=uuid4(),
        org_id=current_user.org_id,
        employee_number=body.employee_number,
        phone_number=body.phone_number,
        department=body.department,
        position=body.position,
    )
    db.add(emp)
    await db.flush()

    user = User(
        id=uuid4(),
        email=body.email or f"employee-{emp.id}@placeholder.internal",
        hashed_password=hash_password(body.password or "ChangeMe123!"),
        full_name=body.full_name,
        role="employee",
        org_id=current_user.org_id,
        is_active=bool(body.email),
        is_verified=False,
    )
    db.add(user)
    await db.flush()
    emp.user_id = user.id

    await audit_svc.log(
        db, "employee.create", org_id=current_user.org_id, user_id=current_user.id,
        resource_type="employee", resource_id=emp.id,
        ip_address=request.client.host if request.client else None,
        details={"full_name": body.full_name},
    )
    await db.commit()

    # Re-fetch with user loaded
    result = await db.execute(
        select(Employee).options(selectinload(Employee.user)).where(Employee.id == emp.id)
    )
    emp = result.scalar_one()
    return _to_response(emp)


@router.get("/", response_model=PaginatedResponse[EmployeeResponse])
async def list_employees(
    page: int = 1,
    page_size: int = 20,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    if current_user.role not in ("super_admin", "org_admin", "org_manager", "org_viewer"):
        raise HTTPException(status_code=403, detail="Insufficient permissions")

    offset = (page - 1) * page_size
    total = (await db.execute(
        select(func.count(Employee.id)).where(Employee.org_id == current_user.org_id)
    )).scalar_one()

    result = await db.execute(
        select(Employee)
        .options(selectinload(Employee.user))
        .where(Employee.org_id == current_user.org_id)
        .order_by(Employee.created_at.desc())
        .offset(offset).limit(page_size)
    )
    employees = result.scalars().all()

    return PaginatedResponse(
        items=[_to_response(e) for e in employees],
        total=total, page=page, page_size=page_size,
        has_next=(offset + page_size) < total, has_prev=page > 1,
    )


@router.get("/{employee_id}", response_model=EmployeeResponse)
async def get_employee(
    employee_id: str,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(
        select(Employee)
        .options(selectinload(Employee.user))
        .where(Employee.id == employee_id, Employee.org_id == current_user.org_id)
    )
    emp = result.scalar_one_or_none()
    if not emp:
        raise HTTPException(status_code=404, detail="Employee not found")
    return _to_response(emp)


@router.patch("/{employee_id}", response_model=EmployeeResponse)
async def update_employee(
    employee_id: str,
    body: EmployeeUpdateRequest,
    request: Request,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    _require_admin(current_user)
    result = await db.execute(
        select(Employee)
        .options(selectinload(Employee.user))
        .where(Employee.id == employee_id, Employee.org_id == current_user.org_id)
    )
    emp = result.scalar_one_or_none()
    if not emp:
        raise HTTPException(status_code=404, detail="Employee not found")

    for field, value in body.model_dump(exclude_unset=True).items():
        if field == "full_name" and emp.user:
            emp.user.full_name = value
        else:
            setattr(emp, field, value)

    await audit_svc.log(
        db, "employee.update", org_id=current_user.org_id, user_id=current_user.id,
        resource_type="employee", resource_id=emp.id,
        ip_address=request.client.host if request.client else None,
    )
    await db.commit()
    await db.refresh(emp)
    return _to_response(emp)


@router.delete("/{employee_id}", status_code=204)
async def delete_employee(
    employee_id: str,
    request: Request,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    _require_admin(current_user)
    result = await db.execute(
        select(Employee).where(Employee.id == employee_id, Employee.org_id == current_user.org_id)
    )
    emp = result.scalar_one_or_none()
    if not emp:
        raise HTTPException(status_code=404, detail="Employee not found")

    await audit_svc.log(
        db, "employee.delete", org_id=current_user.org_id, user_id=current_user.id,
        resource_type="employee", resource_id=emp.id,
        ip_address=request.client.host if request.client else None,
    )
    await db.delete(emp)
    await db.commit()
