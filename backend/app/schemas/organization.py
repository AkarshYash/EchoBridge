"""
Organization schemas
"""
from typing import Optional, Any, Dict
from uuid import UUID
from pydantic import BaseModel, Field


class OrganizationResponse(BaseModel):
    id: UUID
    name: str
    slug: str
    is_active: bool
    max_devices: int
    max_employees: int
    max_storage_gb: int
    settings: Optional[Dict[str, Any]] = None

    model_config = {"from_attributes": True}


class OrganizationUpdateRequest(BaseModel):
    name: Optional[str] = Field(None, min_length=2, max_length=255)
    settings: Optional[Dict[str, Any]] = None
    max_devices: Optional[int] = Field(None, ge=1)
    max_employees: Optional[int] = Field(None, ge=1)
    max_storage_gb: Optional[int] = Field(None, ge=1)


class OrganizationStatsResponse(BaseModel):
    org_id: UUID
    total_employees: int
    total_devices: int
    active_devices: int
    total_recordings: int
    total_recordings_size_gb: float
    pending_uploads: int
    failed_uploads: int
    storage_used_percent: float
