"""
Employee schemas
"""
from typing import Optional
from uuid import UUID
from pydantic import BaseModel, Field


class EmployeeCreateRequest(BaseModel):
    full_name: str = Field(..., min_length=2, max_length=255)
    employee_number: Optional[str] = Field(None, max_length=50)
    phone_number: Optional[str] = Field(None, max_length=20)
    department: Optional[str] = Field(None, max_length=100)
    position: Optional[str] = Field(None, max_length=100)
    email: Optional[str] = None
    password: Optional[str] = Field(None, min_length=8)


class EmployeeUpdateRequest(BaseModel):
    full_name: Optional[str] = Field(None, min_length=2, max_length=255)
    employee_number: Optional[str] = Field(None, max_length=50)
    phone_number: Optional[str] = Field(None, max_length=20)
    department: Optional[str] = Field(None, max_length=100)
    position: Optional[str] = Field(None, max_length=100)


class EmployeeResponse(BaseModel):
    id: UUID
    org_id: UUID
    user_id: Optional[UUID] = None
    employee_number: Optional[str] = None
    phone_number: Optional[str] = None
    department: Optional[str] = None
    position: Optional[str] = None
    full_name: Optional[str] = None
    email: Optional[str] = None

    model_config = {"from_attributes": True}
