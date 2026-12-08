"""
Recording models - call recordings and upload tracking
"""
from datetime import datetime
from sqlalchemy import String, Integer, BigInteger, ForeignKey, Index
from sqlalchemy.orm import Mapped, mapped_column, relationship
from typing import Optional
import enum
from uuid import UUID, uuid4

from .base import Base, TimestampMixin


class CallDirection(str, enum.Enum):
    INCOMING = "incoming"
    OUTGOING = "outgoing"
    UNKNOWN = "unknown"


class CallType(str, enum.Enum):
    SIM_CALL = "sim_call"
    WHATSAPP = "whatsapp"
    TELEGRAM = "telegram"
    SIGNAL = "signal"
    UNKNOWN = "unknown"


class UploadStatus(str, enum.Enum):
    PENDING = "pending"
    IN_PROGRESS = "in_progress"
    COMPLETED = "completed"
    FAILED = "failed"
    RETRYING = "retrying"


class Recording(Base, TimestampMixin):
    __tablename__ = "recordings"

    __table_args__ = (
        Index('idx_recordings_org_created', 'org_id', 'created_at'),
        Index('idx_recordings_employee_created', 'employee_id', 'created_at'),
        Index('idx_recordings_phone_number', 'phone_number'),
    )

    id: Mapped[UUID] = mapped_column(primary_key=True, default=uuid4)
    org_id: Mapped[UUID] = mapped_column(ForeignKey("organizations.id", ondelete="CASCADE"), nullable=False, index=True)
    device_id: Mapped[UUID] = mapped_column(ForeignKey("devices.id", ondelete="CASCADE"), nullable=False, index=True)
    employee_id: Mapped[UUID] = mapped_column(ForeignKey("employees.id", ondelete="CASCADE"), nullable=False, index=True)

    s3_key: Mapped[str] = mapped_column(String(500), nullable=False, unique=True, index=True)
    encryption_key_id: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)

    file_size: Mapped[int] = mapped_column(BigInteger, nullable=False)
    duration_seconds: Mapped[int] = mapped_column(Integer, nullable=False)
    sha256_hash: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    mime_type: Mapped[str] = mapped_column(String(100), nullable=False)

    phone_number: Mapped[str] = mapped_column(String(20), nullable=False)
    contact_name: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    # Store enums as plain strings for SQLite test compatibility
    direction: Mapped[str] = mapped_column(String(20), nullable=False)
    call_type: Mapped[str] = mapped_column(String(20), nullable=False, default="sim_call")

    recorded_at: Mapped[datetime] = mapped_column(nullable=False)
    uploaded_at: Mapped[Optional[datetime]] = mapped_column(nullable=True)
    deleted_at: Mapped[Optional[datetime]] = mapped_column(nullable=True)

    organization = relationship("Organization", back_populates="recordings")
    device = relationship("Device", back_populates="recordings")
    employee = relationship("Employee", back_populates="recordings")
    upload = relationship("RecordingUpload", back_populates="recording", uselist=False)

    def __repr__(self) -> str:
        return f"<Recording {self.phone_number} {self.direction} at {self.recorded_at}>"


class RecordingUpload(Base, TimestampMixin):
    __tablename__ = "recording_uploads"

    id: Mapped[UUID] = mapped_column(primary_key=True, default=uuid4)
    recording_id: Mapped[UUID] = mapped_column(ForeignKey("recordings.id", ondelete="CASCADE"), nullable=False, unique=True, index=True)

    # Store as plain string for SQLite compatibility
    status: Mapped[str] = mapped_column(String(20), nullable=False, default="pending")
    retry_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    error_message: Mapped[Optional[str]] = mapped_column(String(1000), nullable=True)

    started_at: Mapped[Optional[datetime]] = mapped_column(nullable=True)
    completed_at: Mapped[Optional[datetime]] = mapped_column(nullable=True)
    next_retry_at: Mapped[Optional[datetime]] = mapped_column(nullable=True)

    recording = relationship("Recording", back_populates="upload")

    def __repr__(self) -> str:
        return f"<RecordingUpload {self.recording_id} {self.status}>"
