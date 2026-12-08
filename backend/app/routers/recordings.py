"""
Recording router - metadata creation, S3 upload coordination, download/streaming
"""
from datetime import datetime, timedelta, timezone
from typing import Optional
from uuid import uuid4

from fastapi import APIRouter, Depends, HTTPException, Query, Request
from sqlalchemy import select, func, and_
from sqlalchemy.orm import selectinload
from sqlalchemy.ext.asyncio import AsyncSession

from ..database import get_db
from ..dependencies import get_current_user, verify_device_token
from ..models.device import Device
from ..models.employee import Employee
from ..models.recording import Recording, RecordingUpload, UploadStatus
from ..models.user import User
from ..schemas.common import PaginatedResponse
from ..schemas.recording import (
    RecordingCompleteRequest,
    RecordingCreateRequest,
    RecordingDownloadURLResponse,
    RecordingResponse,
    RecordingStreamURLResponse,
    RecordingUploadURLRequest,
    RecordingUploadURLResponse,
)
from ..services import audit as audit_svc
from ..config import settings

router = APIRouter()


def _get_s3():
    from ..utils.s3 import s3_client
    return s3_client


def _s3_key(org_id, recording_id: str, recorded_at: datetime) -> str:
    return f"{org_id}/{recorded_at.year}/{recorded_at.month:02d}/{recording_id}"


_EAGER = [
    selectinload(Recording.upload),
    selectinload(Recording.employee).selectinload(Employee.user),
    selectinload(Recording.device),
]


def _build_response(rec: Recording) -> RecordingResponse:
    r = RecordingResponse.model_validate(rec)
    if rec.upload:
        r.upload_status = rec.upload.status
    if rec.employee and rec.employee.user:
        r.employee_name = rec.employee.user.full_name
    if rec.device:
        r.device_name = rec.device.device_name
    return r


async def _get_recording(db, recording_id, org_id) -> Recording:
    result = await db.execute(
        select(Recording).options(*_EAGER).where(
            Recording.id == recording_id,
            Recording.org_id == org_id,
        )
    )
    return result.scalar_one_or_none()


# ─── Android device endpoints ─────────────────────────────────────────────────

@router.post("/", response_model=RecordingResponse, status_code=201)
async def create_recording(
    body: RecordingCreateRequest,
    request: Request,
    device: Device = Depends(verify_device_token),
    db: AsyncSession = Depends(get_db),
):
    rec_id = uuid4()
    s3_key = _s3_key(device.org_id, str(rec_id), body.recorded_at)

    recording = Recording(
        id=rec_id,
        org_id=device.org_id,
        device_id=device.id,
        employee_id=device.employee_id,
        s3_key=s3_key,
        file_size=body.file_size,
        duration_seconds=body.duration_seconds,
        sha256_hash=body.sha256_hash,
        mime_type=body.mime_type,
        phone_number=body.phone_number,
        contact_name=body.contact_name,
        direction=body.direction,
        call_type=body.call_type,
        recorded_at=body.recorded_at,
    )
    db.add(recording)
    await db.flush()

    upload_record = RecordingUpload(
        id=uuid4(),
        recording_id=recording.id,
        status=UploadStatus.PENDING.value,
    )
    db.add(upload_record)

    await audit_svc.log(
        db, "recording.create", org_id=device.org_id,
        resource_type="recording", resource_id=recording.id,
        ip_address=request.client.host if request.client else None,
        details={"phone_number": body.phone_number, "direction": body.direction},
    )
    await db.commit()

    recording = await _get_recording(db, recording.id, device.org_id)
    return _build_response(recording)


@router.post("/upload-url", response_model=RecordingUploadURLResponse)
async def get_upload_url(
    body: RecordingUploadURLRequest,
    device: Device = Depends(verify_device_token),
    db: AsyncSession = Depends(get_db),
):
    recording = await _get_recording(db, body.recording_id, device.org_id)
    if not recording:
        raise HTTPException(status_code=404, detail="Recording not found")

    if recording.upload and recording.upload.status == UploadStatus.COMPLETED.value:
        raise HTTPException(status_code=409, detail="Recording already uploaded")

    if recording.upload:
        recording.upload.status = UploadStatus.IN_PROGRESS.value
        recording.upload.started_at = datetime.now(timezone.utc)
    await db.commit()

    expires_in = settings.s3_presigned_url_expire_seconds
    upload_url = _get_s3().generate_upload_url(recording.s3_key, expires_in=expires_in)

    return RecordingUploadURLResponse(
        recording_id=recording.id,
        upload_url=upload_url,
        expires_at=datetime.now(timezone.utc) + timedelta(seconds=expires_in),
    )


@router.post("/{recording_id}/complete")
async def complete_upload(
    recording_id: str,
    body: RecordingCompleteRequest,
    request: Request,
    device: Device = Depends(verify_device_token),
    db: AsyncSession = Depends(get_db),
):
    recording = await _get_recording(db, recording_id, device.org_id)
    if not recording:
        raise HTTPException(status_code=404, detail="Recording not found")

    if body.sha256_hash != recording.sha256_hash:
        if recording.upload:
            recording.upload.status = UploadStatus.FAILED.value
            recording.upload.error_message = "SHA-256 hash mismatch"
            recording.upload.retry_count += 1
        await db.commit()
        raise HTTPException(status_code=400, detail="File integrity check failed (SHA-256 mismatch)")

    if not _get_s3().check_file_exists(recording.s3_key):
        if recording.upload:
            recording.upload.status = UploadStatus.FAILED.value
            recording.upload.error_message = "File not found in S3"
        await db.commit()
        raise HTTPException(status_code=400, detail="File not found in storage after upload")

    now = datetime.now(timezone.utc)
    recording.uploaded_at = now
    if recording.upload:
        recording.upload.status = UploadStatus.COMPLETED.value
        recording.upload.completed_at = now
        recording.upload.error_message = None
    device.last_sync_at = now

    await audit_svc.log(
        db, "recording.upload_complete", org_id=device.org_id,
        resource_type="recording", resource_id=recording.id,
        ip_address=request.client.host if request.client else None,
    )
    await db.commit()
    return {"status": "completed", "recording_id": str(recording.id)}


@router.post("/{recording_id}/retry")
async def retry_upload(
    recording_id: str,
    device: Device = Depends(verify_device_token),
    db: AsyncSession = Depends(get_db),
):
    recording = await _get_recording(db, recording_id, device.org_id)
    if not recording:
        raise HTTPException(status_code=404, detail="Recording not found")
    if not recording.upload:
        raise HTTPException(status_code=400, detail="No upload record")
    if recording.upload.status == UploadStatus.COMPLETED.value:
        raise HTTPException(status_code=409, detail="Upload already completed")
    if recording.upload.retry_count >= settings.upload_retry_max_attempts:
        raise HTTPException(status_code=429, detail="Maximum retry attempts reached")

    recording.upload.status = UploadStatus.RETRYING.value
    recording.upload.retry_count += 1
    await db.commit()
    return {"status": "retrying", "retry_count": recording.upload.retry_count}


# ─── Admin / dashboard endpoints ─────────────────────────────────────────────

@router.get("/", response_model=PaginatedResponse[RecordingResponse])
async def list_recordings(
    employee_id: Optional[str] = None,
    device_id: Optional[str] = None,
    phone_number: Optional[str] = None,
    direction: Optional[str] = None,
    call_type: Optional[str] = None,
    date_from: Optional[datetime] = None,
    date_to: Optional[datetime] = None,
    upload_status: Optional[str] = None,
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    if current_user.role not in ("super_admin", "org_admin", "org_manager", "org_viewer"):
        raise HTTPException(status_code=403, detail="Insufficient permissions")

    filters = [Recording.org_id == current_user.org_id, Recording.deleted_at == None]  # noqa: E711
    if employee_id:
        filters.append(Recording.employee_id == employee_id)
    if device_id:
        filters.append(Recording.device_id == device_id)
    if phone_number:
        filters.append(Recording.phone_number.ilike(f"%{phone_number}%"))
    if direction:
        filters.append(Recording.direction == direction)
    if call_type:
        filters.append(Recording.call_type == call_type)
    if date_from:
        filters.append(Recording.recorded_at >= date_from)
    if date_to:
        filters.append(Recording.recorded_at <= date_to)

    if upload_status:
        q = select(Recording).join(RecordingUpload).where(and_(*filters, RecordingUpload.status == upload_status))
        cq = select(func.count(Recording.id)).join(RecordingUpload).where(and_(*filters, RecordingUpload.status == upload_status))
    else:
        q = select(Recording).where(and_(*filters))
        cq = select(func.count(Recording.id)).where(and_(*filters))

    total = (await db.execute(cq)).scalar_one()
    offset = (page - 1) * page_size
    result = await db.execute(
        q.options(*_EAGER).order_by(Recording.recorded_at.desc()).offset(offset).limit(page_size)
    )
    recordings = result.scalars().all()

    return PaginatedResponse(
        items=[_build_response(r) for r in recordings],
        total=total, page=page, page_size=page_size,
        has_next=(offset + page_size) < total, has_prev=page > 1,
    )


@router.get("/{recording_id}", response_model=RecordingResponse)
async def get_recording(
    recording_id: str,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    rec = await _get_recording(db, recording_id, current_user.org_id)
    if not rec or rec.deleted_at:
        raise HTTPException(status_code=404, detail="Recording not found")
    return _build_response(rec)


@router.get("/{recording_id}/download-url", response_model=RecordingDownloadURLResponse)
async def get_download_url(
    recording_id: str,
    request: Request,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    rec = await _get_recording(db, recording_id, current_user.org_id)
    if not rec or rec.deleted_at:
        raise HTTPException(status_code=404, detail="Recording not found")
    if not rec.uploaded_at:
        raise HTTPException(status_code=409, detail="Recording has not been uploaded yet")

    ext = "." + rec.mime_type.split("/")[-1] if "/" in rec.mime_type else ".ogg"
    filename = f"{rec.recorded_at.strftime('%Y%m%d_%H%M%S')}_{rec.direction}_{rec.phone_number}{ext}"
    expires_in = settings.s3_presigned_url_expire_seconds
    url = _get_s3().generate_download_url(rec.s3_key, expires_in=expires_in, filename=filename)

    await audit_svc.log(db, "recording.download", org_id=current_user.org_id, user_id=current_user.id,
                        resource_type="recording", resource_id=rec.id,
                        ip_address=request.client.host if request.client else None)
    await db.commit()

    return RecordingDownloadURLResponse(
        recording_id=rec.id, download_url=url, filename=filename,
        expires_at=datetime.now(timezone.utc) + timedelta(seconds=expires_in),
    )


@router.get("/{recording_id}/stream-url", response_model=RecordingStreamURLResponse)
async def get_stream_url(
    recording_id: str,
    request: Request,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    rec = await _get_recording(db, recording_id, current_user.org_id)
    if not rec or rec.deleted_at:
        raise HTTPException(status_code=404, detail="Recording not found")
    if not rec.uploaded_at:
        raise HTTPException(status_code=409, detail="Recording has not been uploaded yet")

    expires_in = settings.s3_presigned_url_expire_seconds
    url = _get_s3().generate_streaming_url(rec.s3_key, expires_in=expires_in)

    await audit_svc.log(db, "recording.stream", org_id=current_user.org_id, user_id=current_user.id,
                        resource_type="recording", resource_id=rec.id,
                        ip_address=request.client.host if request.client else None)
    await db.commit()

    return RecordingStreamURLResponse(
        recording_id=rec.id, stream_url=url, mime_type=rec.mime_type,
        expires_at=datetime.now(timezone.utc) + timedelta(seconds=expires_in),
    )


@router.delete("/{recording_id}", status_code=204)
async def delete_recording(
    recording_id: str,
    request: Request,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    if current_user.role not in ("super_admin", "org_admin"):
        raise HTTPException(status_code=403, detail="Admin role required")

    rec = await _get_recording(db, recording_id, current_user.org_id)
    if not rec:
        raise HTTPException(status_code=404, detail="Recording not found")

    rec.deleted_at = datetime.now(timezone.utc)
    await audit_svc.log(db, "recording.delete", org_id=current_user.org_id, user_id=current_user.id,
                        resource_type="recording", resource_id=rec.id,
                        ip_address=request.client.host if request.client else None)
    await db.commit()
