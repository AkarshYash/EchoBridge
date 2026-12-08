"""
Tests for employee management
"""
import pytest
from httpx import AsyncClient

from .conftest import register_org, login

pytestmark = pytest.mark.asyncio


async def _setup(client, slug):
    await register_org(client, slug=slug)
    token = await login(client, f"admin@{slug}.com", "Password123!")
    return token


async def test_create_and_list_employees(client: AsyncClient):
    token = await _setup(client, "emptest1")

    resp = await client.post(
        "/api/v1/employees/",
        headers={"Authorization": f"Bearer {token}"},
        json={"full_name": "Eve Adams", "phone_number": "+15550001111", "department": "Sales"},
    )
    assert resp.status_code == 201
    emp = resp.json()
    assert emp["full_name"] == "Eve Adams"

    list_resp = await client.get(
        "/api/v1/employees/",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert list_resp.status_code == 200
    assert list_resp.json()["total"] >= 1


async def test_update_employee(client: AsyncClient):
    token = await _setup(client, "empupd1")
    resp = await client.post(
        "/api/v1/employees/",
        headers={"Authorization": f"Bearer {token}"},
        json={"full_name": "Frank Booth"},
    )
    emp_id = resp.json()["id"]

    upd = await client.patch(
        f"/api/v1/employees/{emp_id}",
        headers={"Authorization": f"Bearer {token}"},
        json={"department": "Engineering"},
    )
    assert upd.status_code == 200
    assert upd.json()["department"] == "Engineering"


async def test_delete_employee(client: AsyncClient):
    token = await _setup(client, "empdel1")
    resp = await client.post(
        "/api/v1/employees/",
        headers={"Authorization": f"Bearer {token}"},
        json={"full_name": "Grace Hopper"},
    )
    emp_id = resp.json()["id"]

    del_resp = await client.delete(
        f"/api/v1/employees/{emp_id}",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert del_resp.status_code == 204

    get_resp = await client.get(
        f"/api/v1/employees/{emp_id}",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert get_resp.status_code == 404
