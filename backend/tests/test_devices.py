"""
Tests for device registration and management
"""
import pytest
from httpx import AsyncClient

from .conftest import register_org, login

pytestmark = pytest.mark.asyncio


async def _create_employee(client, token, name="Alice") -> str:
    resp = await client.post(
        "/api/v1/employees/",
        headers={"Authorization": f"Bearer {token}"},
        json={"full_name": name, "phone_number": "+15551234567"},
    )
    assert resp.status_code == 201, resp.text
    return resp.json()["id"]


async def _get_code(client, token, employee_id) -> str:
    resp = await client.post(
        "/api/v1/devices/registration-code",
        headers={"Authorization": f"Bearer {token}"},
        json={"employee_id": employee_id, "device_name": "Samsung S24"},
    )
    assert resp.status_code == 200, resp.text
    return resp.json()["registration_code"]


async def test_device_registration_full_flow(client: AsyncClient):
    await register_org(client, slug="devtest1")
    token = await login(client, "admin@devtest1.com", "Password123!")

    emp_id = await _create_employee(client, token)
    code = await _get_code(client, token, emp_id)

    # Android app calls /register
    resp = await client.post("/api/v1/devices/register", json={
        "device_id": "android-device-001",
        "device_name": "Samsung S24",
        "registration_code": code,
        "manufacturer": "Samsung",
        "model": "SM-S921B",
        "android_version": "14",
        "app_version": "1.5.8",
    })
    assert resp.status_code == 201, resp.text
    data = resp.json()
    assert data["device_id"] == "android-device-001"
    assert data["device_token"]


async def test_device_registration_invalid_code(client: AsyncClient):
    resp = await client.post("/api/v1/devices/register", json={
        "device_id": "android-device-002",
        "device_name": "Test",
        "registration_code": "BADCODE1",
    })
    assert resp.status_code == 400


async def test_duplicate_device_id_rejected(client: AsyncClient):
    await register_org(client, slug="devdup")
    token = await login(client, "admin@devdup.com", "Password123!")
    emp_id = await _create_employee(client, token, name="Bob")
    code1 = await _get_code(client, token, emp_id)
    code2 = await _get_code(client, token, emp_id)

    await client.post("/api/v1/devices/register", json={
        "device_id": "dup-device-id",
        "device_name": "Phone",
        "registration_code": code1,
    })
    resp = await client.post("/api/v1/devices/register", json={
        "device_id": "dup-device-id",   # same device_id
        "device_name": "Phone",
        "registration_code": code2,
    })
    assert resp.status_code == 409


async def test_list_devices_requires_auth(client: AsyncClient):
    resp = await client.get("/api/v1/devices/")
    assert resp.status_code == 403


async def test_revoke_device(client: AsyncClient):
    await register_org(client, slug="revoke1")
    token = await login(client, "admin@revoke1.com", "Password123!")
    emp_id = await _create_employee(client, token, name="Carol")
    code = await _get_code(client, token, emp_id)

    reg_resp = await client.post("/api/v1/devices/register", json={
        "device_id": "revoke-device-001",
        "device_name": "Pixel 8",
        "registration_code": code,
    })
    device_db_id = reg_resp.json()["device_db_id"]

    # Revoke
    resp = await client.delete(
        f"/api/v1/devices/{device_db_id}",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert resp.status_code == 204
