"""
Device schemas
"""
from datetime import datetime
from typing import Optional, Any, Dict
from uuid import UUID
from pydantic import BaseModel, Field


class DeviceRegisterRequest(BaseModel):
    device_id: str = Field(..., min_length=1, max_length=255)
    device_name: str = Field(..., min_length=1, max_length=255)
    registration_code: str = Field(...)
    manufacturer: Optional[str] = Field(None, max_length=100)
    model: Optional[str] = Field(None, max_length=100)
    android_version: Optional[str] = Field(None, max_length=50)
    app_version: Optional[str] = Field(None, max_length=50)


class DeviceRegistrationCodeRequest(BaseModel):
    employee_id: UUID
    device_name: str = Field(..., min_length=1, max_length=255)


class DeviceRegistrationCodeResponse(BaseModel):
    registration_code: str
    expires_at: datetime
    employee_id: UUID
    employee_name: str


class DeviceRegisterResponse(BaseModel):
    device_id: str
    device_db_id: UUID
    device_token: str
    org_id: UUID
    employee_id: UUID


class DeviceUpdateRequest(BaseModel):
    device_name: Optional[str] = Field(None, min_length=1, max_length=255)
    is_active: Optional[bool] = None
    config: Optional[Dict[str, Any]] = None
    app_version: Optional[str] = Field(None, max_length=50)


class DeviceResponse(BaseModel):
    id: UUID
    org_id: UUID
    employee_id: UUID
    device_id: str
    device_name: str
    manufacturer: Optional[str] = None
    model: Optional[str] = None
    android_version: Optional[str] = None
    app_version: Optional[str] = None
    is_active: bool
    last_seen_at: Optional[datetime] = None
    last_sync_at: Optional[datetime] = None
    employee_name: Optional[str] = None

    model_config = {"from_attributes": True}
