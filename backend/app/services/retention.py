"""
Retention policy enforcement service
"""
from datetime import datetime, timedelta
import logging

from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession

from ..models.recording import Recording
from ..models.retention_policy import RetentionPolicy
from ..utils.s3 import s3_client

logger = logging.getLogger(__name__)


async def enforce_retention(db: AsyncSession) -> int:
    """
    Delete recordings that have exceeded their organization's retention period.

    Soft-deletes first (sets deleted_at), then permanently removes files after
    the grace period has elapsed.

    Returns:
        Number of recordings permanently deleted this run.
    """
    now = datetime.utcnow()
    deleted_count = 0

    # Fetch all active retention policies
    policies_result = await db.execute(
        select(RetentionPolicy).where(RetentionPolicy.auto_delete_enabled == True)
    )
    policies = policies_result.scalars().all()

    for policy in policies:
        cutoff = now - timedelta(days=policy.retention_days)
        grace_cutoff = now - timedelta(days=policy.grace_period_days)

        # 1. Soft-delete recordings older than retention_days (not yet soft-deleted)
        await db.execute(
            update(Recording)
            .where(
                Recording.org_id == policy.org_id,
                Recording.recorded_at < cutoff,
                Recording.deleted_at == None,  # noqa: E711
            )
            .values(deleted_at=now)
        )

        # 2. Hard-delete recordings whose grace period has also elapsed
        hard_delete_result = await db.execute(
            select(Recording).where(
                Recording.org_id == policy.org_id,
                Recording.deleted_at < grace_cutoff,
            )
        )
        to_hard_delete = hard_delete_result.scalars().all()

        for recording in to_hard_delete:
            try:
                s3_client.delete_file(recording.s3_key)
            except Exception as exc:
                logger.warning("Failed to delete S3 object %s: %s", recording.s3_key, exc)
            await db.delete(recording)
            deleted_count += 1

    await db.commit()
    logger.info("Retention sweep: permanently deleted %d recording(s)", deleted_count)
    return deleted_count
