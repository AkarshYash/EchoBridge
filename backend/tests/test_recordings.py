"""
Tests for recording upload flow, downloads, streaming, and access control
"""
import pytest
from datetime import datetime, timezone
from httpx import AsyncClient
from unittest.mock import patch

from .conftest import register_org, login

pytestmark = pytest.mark.asyncio


async def _full_device_setup(client, slug):
    """Register org, employee, device. Returns (admin_token, device_token)."""
    await register_org(client, slug=slug)
    admin_token = await login(client, f"admin@{slug}.com", "Password123!")

    # Create employee
    emp_resp = await client.post(
        "/api/v1/employees/",
        headers={"Authorization": f"Bearer {admin_token}"},
        json={"full_name": "Dave", "phone_number": "+15555000001"},
    )
    emp_id = emp_resp.json()["id"]

    # Get registration code
    code_resp = await client.post(
        "/api/v1/devices/registration-code",
        headers={"Authorization": f"Bearer {admin_token}"},
        json={"employee_id": emp_id, "device_name": f"Phone-{slug}"},
    )
    code = code_resp.json()["registration_code"]

    # Register device
    reg_resp = await client.post("/api/v1/devices/register", json={
        "device_id": f"device-{slug}",
        "device_name": f"Phone-{slug}",
        "registration_code": code,
        "app_version": "1.5.8",
    })
    device_token = reg_resp.json()["device_token"]
    return admin_token, device_token


_SAMPLE_RECORDING = {
    "duration_seconds": 90,
    "file_size": 150000,
    "phone_number": "+15559876543",
    "direction": "incoming",
    "call_type": "sim_call",
    "recorded_at": "2026-12-08T10:00:00Z",
    "sha256_hash": "a" * 64,
    "mime_type": "audio/ogg",
}


async def test_full_upload_flow(client: AsyncClient):
    admin_token, device_token = await _full_device_setup(client, "recflow1")

    # 1. Create metadata
    resp = await client.post(
        "/api/v1/recordings/",
        headers={"Authorization": f"Bearer {device_token}"},
        json=_SAMPLE_RECORDING,
    )
    assert resp.status_code == 201, resp.text
    rec = resp.json()
    rec_id = rec["id"]
    assert rec["upload_status"] == "pending"

    # 2. Get upload URL
    resp2 = await client.post(
        "/api/v1/recordings/upload-url",
        headers={"Authorization": f"Bearer {device_token}"},
        json={"recording_id": rec_id},
    )
    assert resp2.status_code == 200
    assert resp2.json()["upload_url"].startswith("https://")

    # 3. Mark complete (S3 existence check is mocked to True)
    resp3 = await client.post(
        f"/api/v1/recordings/{rec_id}/complete",
        headers={"Authorization": f"Bearer {device_token}"},
        json={"sha256_hash": "a" * 64},
    )
    assert resp3.status_code == 200
    assert resp3.json()["status"] == "completed"


async def test_complete_with_wrong_hash(client: AsyncClient):
    _, device_token = await _full_device_setup(client, "badhash1")

    resp = await client.post(
        "/api/v1/recordings/",
        headers={"Authorization": f"Bearer {device_token}"},
        json=_SAMPLE_RECORDING,
    )
    rec_id = resp.json()["id"]

    await client.post(
        "/api/v1/recordings/upload-url",
        headers={"Authorization": f"Bearer {device_token}"},
        json={"recording_id": rec_id},
    )

    resp3 = await client.post(
        f"/api/v1/recordings/{rec_id}/complete",
        headers={"Authorization": f"Bearer {device_token}"},
        json={"sha256_hash": "b" * 64},  # Wrong hash
    )
    assert resp3.status_code == 400


async def test_admin_can_list_recordings(client: AsyncClient):
    admin_token, device_token = await _full_device_setup(client, "adminlist1")

    await client.post(
        "/api/v1/recordings/",
        headers={"Authorization": f"Bearer {device_token}"},
        json=_SAMPLE_RECORDING,
    )

    resp = await client.get(
        "/api/v1/recordings/",
        headers={"Authorization": f"Bearer {admin_token}"},
    )
    assert resp.status_code == 200
    assert resp.json()["total"] >= 1


async def test_org_isolation(client: AsyncClient):
    """Org A cannot see Org B's recordings."""
    _, device_token_a = await _full_device_setup(client, "isolationa")
    admin_token_b, _ = await _full_device_setup(client, "isolationb")

    await client.post(
        "/api/v1/recordings/",
        headers={"Authorization": f"Bearer {device_token_a}"},
        json=_SAMPLE_RECORDING,
    )

    resp = await client.get(
        "/api/v1/recordings/",
        headers={"Authorization": f"Bearer {admin_token_b}"},
    )
    assert resp.status_code == 200
    assert resp.json()["total"] == 0


async def test_download_url_requires_completed_upload(client: AsyncClient):
    admin_token, device_token = await _full_device_setup(client, "dlpending1")

    resp = await client.post(
        "/api/v1/recordings/",
        headers={"Authorization": f"Bearer {device_token}"},
        json=_SAMPLE_RECORDING,
    )
    rec_id = resp.json()["id"]

    # Upload not completed yet
    resp2 = await client.get(
        f"/api/v1/recordings/{rec_id}/download-url",
        headers={"Authorization": f"Bearer {admin_token}"},
    )
    assert resp2.status_code == 409


async def test_delete_recording(client: AsyncClient):
    admin_token, device_token = await _full_device_setup(client, "delrec1")

    resp = await client.post(
        "/api/v1/recordings/",
        headers={"Authorization": f"Bearer {device_token}"},
        json=_SAMPLE_RECORDING,
    )
    rec_id = resp.json()["id"]

    del_resp = await client.delete(
        f"/api/v1/recordings/{rec_id}",
        headers={"Authorization": f"Bearer {admin_token}"},
    )
    assert del_resp.status_code == 204

    get_resp = await client.get(
        f"/api/v1/recordings/{rec_id}",
        headers={"Authorization": f"Bearer {admin_token}"},
    )
    assert get_resp.status_code == 404


async def test_recording_retry_upload(client: AsyncClient):
    _, device_token = await _full_device_setup(client, "retrytest1")

    resp = await client.post(
        "/api/v1/recordings/",
        headers={"Authorization": f"Bearer {device_token}"},
        json=_SAMPLE_RECORDING,
    )
    rec_id = resp.json()["id"]

    retry_resp = await client.post(
        f"/api/v1/recordings/{rec_id}/retry",
        headers={"Authorization": f"Bearer {device_token}"},
    )
    assert retry_resp.status_code == 200
    assert retry_resp.json()["retry_count"] == 1
