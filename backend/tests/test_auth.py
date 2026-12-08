"""
Tests for authentication endpoints
"""
import pytest
from httpx import AsyncClient

from .conftest import register_org, login

pytestmark = pytest.mark.asyncio


async def test_register_org(client: AsyncClient):
    data = await register_org(client, slug="authtest")
    assert data["organization_slug"] == "authtest"
    assert "admin_user" in data
    assert data["tokens"]["access_token"]


async def test_register_duplicate_slug(client: AsyncClient):
    await register_org(client, slug="dupslug")
    resp = await client.post("/api/v1/auth/register", json={
        "organization_name": "Dup",
        "organization_slug": "dupslug",
        "admin_email": "admin2@dupslug.com",
        "admin_password": "Password123!",
        "admin_full_name": "Admin 2",
    })
    assert resp.status_code == 409


async def test_register_duplicate_email(client: AsyncClient):
    await register_org(client, slug="dupe1")
    resp = await client.post("/api/v1/auth/register", json={
        "organization_name": "Dup2",
        "organization_slug": "dupe2",
        "admin_email": "admin@dupe1.com",   # same email
        "admin_password": "Password123!",
        "admin_full_name": "Admin 2",
    })
    assert resp.status_code == 409


async def test_login_success(client: AsyncClient):
    await register_org(client, slug="logintest")
    token = await login(client, "admin@logintest.com", "Password123!")
    assert token


async def test_login_wrong_password(client: AsyncClient):
    await register_org(client, slug="loginwrong")
    resp = await client.post("/api/v1/auth/login", json={
        "email": "admin@loginwrong.com",
        "password": "WrongPassword1!",
    })
    assert resp.status_code == 401


async def test_get_me(client: AsyncClient):
    await register_org(client, slug="metest")
    token = await login(client, "admin@metest.com", "Password123!")
    resp = await client.get(
        "/api/v1/auth/me",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert resp.status_code == 200
    assert resp.json()["email"] == "admin@metest.com"


async def test_refresh_token(client: AsyncClient):
    data = await register_org(client, slug="refreshtest")
    refresh = data["tokens"]["refresh_token"]
    resp = await client.post("/api/v1/auth/refresh", json={"refresh_token": refresh})
    assert resp.status_code == 200
    assert resp.json()["access_token"]


async def test_change_password(client: AsyncClient):
    await register_org(client, slug="chpwtest")
    token = await login(client, "admin@chpwtest.com", "Password123!")
    resp = await client.post(
        "/api/v1/auth/change-password",
        headers={"Authorization": f"Bearer {token}"},
        json={"current_password": "Password123!", "new_password": "NewPassword9!"},
    )
    assert resp.status_code == 200
    # Old password no longer works
    resp2 = await client.post("/api/v1/auth/login", json={
        "email": "admin@chpwtest.com",
        "password": "Password123!",
    })
    assert resp2.status_code == 401


async def test_weak_password_rejected(client: AsyncClient):
    resp = await client.post("/api/v1/auth/register", json={
        "organization_name": "Weak",
        "organization_slug": "weakpw",
        "admin_email": "a@weak.com",
        "admin_password": "weak",   # too short, no uppercase, no digit
        "admin_full_name": "A B",
    })
    assert resp.status_code == 422
