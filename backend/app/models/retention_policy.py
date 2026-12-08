"""
Retention policy model - automatic recording deletion
"""
from sqlalchemy import Integer, Boolean, ForeignKey
from sqlalchemy.orm import Mapped, mapped_column, relationship
from uuid import UUID, uuid4

from .base import Base, TimestampMixin


class RetentionPolicy(Base, TimestampMixin):
    """Retention policy for automatic recording deletion"""
    
    __tablename__ = "retention_policies"
    
    id: Mapped[UUID] = mapped_column(primary_key=True, default=uuid4)
    
    # Organization relationship
    org_id: Mapped[UUID] = mapped_column(ForeignKey("organizations.id", ondelete="CASCADE"), nullable=False, unique=True, index=True)
    
    # Policy settings
    retention_days: Mapped[int] = mapped_column(Integer, nullable=False)  # Keep recordings for N days
    auto_delete_enabled: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    
    # Grace period before permanent deletion
    grace_period_days: Mapped[int] = mapped_column(Integer, nullable=False, default=7)  # Soft-deleted recordings kept for N days
    
    # Relationships
    organization = relationship("Organization", back_populates="retention_policies")
    
    def __repr__(self) -> str:
        return f"<RetentionPolicy org={self.org_id} retention={self.retention_days}d>"
