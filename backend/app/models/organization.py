"""
Organization model - companies using the platform
"""
from sqlalchemy import String, Boolean, JSON
from sqlalchemy.orm import Mapped, mapped_column, relationship
from typing import Optional, Dict, Any
from uuid import UUID, uuid4

from .base import Base, TimestampMixin


class Organization(Base, TimestampMixin):
    """Organization/Company entity"""
    
    __tablename__ = "organizations"
    
    id: Mapped[UUID] = mapped_column(primary_key=True, default=uuid4)
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    slug: Mapped[str] = mapped_column(String(100), unique=True, nullable=False, index=True)
    
    # Settings stored as JSON
    settings: Mapped[Optional[Dict[str, Any]]] = mapped_column(JSON, nullable=True)
    
    # Subscription and status
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    max_devices: Mapped[int] = mapped_column(nullable=False, default=50)
    max_employees: Mapped[int] = mapped_column(nullable=False, default=100)
    max_storage_gb: Mapped[int] = mapped_column(nullable=False, default=100)
    
    # Relationships
    users = relationship("User", back_populates="organization")
    employees = relationship("Employee", back_populates="organization", cascade="all, delete-orphan")
    devices = relationship("Device", back_populates="organization")
    recordings = relationship("Recording", back_populates="organization")
    retention_policies = relationship("RetentionPolicy", back_populates="organization", cascade="all, delete-orphan")
    audit_logs = relationship("AuditLog", back_populates="organization")
    
    def __repr__(self) -> str:
        return f"<Organization {self.name} ({self.slug})>"
