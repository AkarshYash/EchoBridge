"""
Employee model - company employees with assigned devices
"""
from sqlalchemy import String, ForeignKey
from sqlalchemy.orm import Mapped, mapped_column, relationship
from typing import Optional
from uuid import UUID, uuid4

from .base import Base, TimestampMixin


class Employee(Base, TimestampMixin):
    """Employee - company staff member"""
    
    __tablename__ = "employees"
    
    id: Mapped[UUID] = mapped_column(primary_key=True, default=uuid4)
    
    # Organization relationship
    org_id: Mapped[UUID] = mapped_column(ForeignKey("organizations.id", ondelete="CASCADE"), nullable=False, index=True)
    
    # User account relationship (optional - employee might not have dashboard access)
    user_id: Mapped[Optional[UUID]] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"), nullable=True, index=True)
    
    # Employee details
    employee_number: Mapped[Optional[str]] = mapped_column(String(50), nullable=True)
    phone_number: Mapped[Optional[str]] = mapped_column(String(20), nullable=True, index=True)
    department: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    position: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    
    # Relationships
    organization = relationship("Organization", back_populates="employees")
    user = relationship("User", back_populates="employee")
    devices = relationship("Device", back_populates="employee")
    recordings = relationship("Recording", back_populates="employee")
    
    def __repr__(self) -> str:
        name = self.user.full_name if self.user else f"Employee {self.employee_number}"
        return f"<Employee {name}>"
