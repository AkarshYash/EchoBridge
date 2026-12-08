"""
Audit logging service - records all security-relevant actions
"""
from datetime import datetime
from typing import Optional, Any, Dict
from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from ..models.audit_log import AuditLog


async def log(
    db: AsyncSession,
    action: str,
    *,
    org_id: Optional[UUID] = None,
    user_id: Optional[UUID] = None,
    resource_type: Optional[str] = None,
    resource_id: Optional[UUID] = None,
    ip_address: Optional[str] = None,
    user_agent: Optional[str] = None,
    details: Optional[Dict[str, Any]] = None,
) -> None:
    """
    Write a single audit log entry.

    This function does NOT commit; the caller's session commit covers it
    so the log entry is atomic with the business operation.
    """
    entry = AuditLog(
        org_id=org_id,
        user_id=user_id,
        action=action,
        resource_type=resource_type,
        resource_id=resource_id,
        ip_address=ip_address,
        user_agent=user_agent,
        details=details,
        timestamp=datetime.utcnow(),
    )
    db.add(entry)
