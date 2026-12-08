"""
Recording schemas
"""
from datetime import datetime
from typing import Optional
from uuid import UUID
from pydantic import BaseModel, Field


class RecordingCreateRequest(BaseModel):
    duration_seconds: int = Field(..., ge=1)
    file_size: int = Field(..., ge=1)
    phone_number: str = Field(..., max_length=20)
    contact_name: Optional[str] = Field(None, max_length=255)
    direction: str = Field(..., description="incoming | outgoing | unknown")
    call_type: str = Field(default="sim_call", description="sim_call | whatsapp | telegram | signal")
    recorded_at: datetime
    sha256_hash: str = Field(..., min_length=64, max_length=64)
    mime_type: str = Field(default="audio/ogg", max_length=100)
    original_filename: Optional[str] = Field(None, max_length=255)


class RecordingUploadURLRequest(BaseModel):
    recording_id: UUID


class RecordingUploadURLResponse(BaseModel):
    recording_id: UUID
    upload_url: str
    expires_at: datetime


class RecordingCompleteRequest(BaseModel):
    sha256_hash: str = Field(..., min_length=64, max_length=64)


class RecordingResponse(BaseModel):
    id: UUID
    org_id: UUID
    device_id: UUID
    employee_id: UUID
    duration_seconds: int
    file_size: int
    phone_number: str
    contact_name: Optional[str] = None
    direction: str
    call_type: str
    recorded_at: datetime
    uploaded_at: Optional[datetime] = None
    deleted_at: Optional[datetime] = None
    upload_status: Optional[str] = None
    employee_name: Optional[str] = None
    device_name: Optional[str] = None

    model_config = {"from_attributes": True}


class RecordingDownloadURLResponse(BaseModel):
    recording_id: UUID
    download_url: str
    expires_at: datetime
    filename: str


class RecordingStreamURLResponse(BaseModel):
    recording_id: UUID
    stream_url: str
    expires_at: datetime
    mime_type: str
