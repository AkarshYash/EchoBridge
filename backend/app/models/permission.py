"""
Permission model - role-based access control
"""
from sqlalchemy import String, ForeignKey, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship
from typing import Optional
from uuid import UUID, uuid4

from .base import Base, TimestampMixin


class Permission(Base, TimestampMixin):
    """User permissions for fine-grained access control"""
    
    __tablename__ = "permissions"
    
    __table_args__ = (
        UniqueConstraint('user_id', 'resource_type', 'resource_id', name='uq_user_resource'),
    )
    
    id: Mapped[UUID] = mapped_column(primary_key=True, default=uuid4)
    
    # User relationship
    user_id: Mapped[UUID] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    
    # Resource identification
    resource_type: Mapped[str] = mapped_column(String(50), nullable=False)  # e.g., "recording", "employee", "device"
    resource_id: Mapped[Optional[UUID]] = mapped_column(nullable=True)  # Specific resource ID, NULL = all resources of type
    
    # Permission level
    permission_level: Mapped[str] = mapped_column(String(50), nullable=False)  # e.g., "view", "edit", "delete", "admin"
    
    # Relationships
    user = relationship("User", back_populates="permissions")
    
    def __repr__(self) -> str:
        return f"<Permission {self.user_id} {self.resource_type}:{self.permission_level}>"
