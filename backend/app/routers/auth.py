"""
Authentication router - register, login, token refresh, change password
"""
from datetime import datetime, timedelta, timezone
from typing import Optional
from uuid import uuid4

from fastapi import APIRouter, Depends, HTTPException, Request, status
from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession

from ..database import get_db
from ..dependencies import get_current_user
from ..models.organization import Organization
from ..models.user import User, UserRole
from ..schemas.auth import (
    ChangePasswordRequest,
    LoginRequest,
    LoginResponse,
    RefreshTokenRequest,
    RegisterRequest,
    RegisterResponse,
    TokenResponse,
    UserResponse,
)
from ..services import audit as audit_svc
from ..utils.auth import (
    create_access_token,
    create_refresh_token,
    decode_token,
    hash_password,
    verify_password,
)
from ..config import settings

router = APIRouter()


def _make_tokens(user: User) -> TokenResponse:
    payload = {
        "sub": str(user.id),
        "org_id": str(user.org_id) if user.org_id else None,
        "role": user.role if isinstance(user.role, str) else user.role.value,
    }
    access = create_access_token(payload)
    refresh = create_refresh_token({"sub": str(user.id)})
    return TokenResponse(
        access_token=access,
        refresh_token=refresh,
        expires_in=settings.jwt_access_token_expire_minutes * 60,
    )


@router.post("/register", response_model=RegisterResponse, status_code=status.HTTP_201_CREATED)
async def register(
    body: RegisterRequest,
    request: Request,
    db: AsyncSession = Depends(get_db),
):
    """Register a new organization with an initial admin user."""

    # Slug uniqueness
    slug_check = await db.execute(
        select(Organization).where(Organization.slug == body.organization_slug)
    )
    if slug_check.scalar_one_or_none():
        raise HTTPException(status_code=409, detail="Organization slug already in use")

    # Email uniqueness
    email_check = await db.execute(
        select(User).where(User.email == body.admin_email)
    )
    if email_check.scalar_one_or_none():
        raise HTTPException(status_code=409, detail="Email already registered")

    org = Organization(
        id=uuid4(),
        name=body.organization_name,
        slug=body.organization_slug,
        is_active=True,
    )
    db.add(org)
    await db.flush()  # populate org.id

    admin = User(
        id=uuid4(),
        email=body.admin_email,
        hashed_password=hash_password(body.admin_password),
        full_name=body.admin_full_name,
        role=UserRole.ORG_ADMIN,
        org_id=org.id,
        is_active=True,
        is_verified=True,
    )
    db.add(admin)
    await db.flush()

    await audit_svc.log(
        db,
        "org.register",
        org_id=org.id,
        user_id=admin.id,
        resource_type="organization",
        resource_id=org.id,
        ip_address=request.client.host if request.client else None,
        details={"org_name": org.name, "admin_email": admin.email},
    )
    await db.commit()
    await db.refresh(admin)

    tokens = _make_tokens(admin)
    return RegisterResponse(
        organization_id=org.id,
        organization_name=org.name,
        organization_slug=org.slug,
        admin_user=UserResponse.model_validate(admin),
        tokens=tokens,
    )


@router.post("/login", response_model=LoginResponse)
async def login(
    body: LoginRequest,
    request: Request,
    db: AsyncSession = Depends(get_db),
):
    """Authenticate with email + password, receive JWT tokens."""

    result = await db.execute(select(User).where(User.email == body.email))
    user: Optional[User] = result.scalar_one_or_none()

    async def _fail_login(user: Optional[User]) -> None:
        if user:
            user.failed_login_attempts += 1
            if user.failed_login_attempts >= settings.max_login_attempts:
                user.locked_until = datetime.now(timezone.utc) + timedelta(
                    minutes=settings.lockout_duration_minutes
                )
            await db.commit()
        await audit_svc.log(
            db, "user.login.failed",
            ip_address=request.client.host if request.client else None,
            details={"email": body.email},
        )
        await db.commit()
        raise HTTPException(status_code=401, detail="Incorrect email or password")

    if not user or not user.is_active:
        await _fail_login(None)

    if user.is_locked():
        raise HTTPException(status_code=403, detail="Account temporarily locked. Try again later.")

    if not verify_password(body.password, user.hashed_password):
        await _fail_login(user)

    # Successful login
    user.failed_login_attempts = 0
    user.locked_until = None
    user.last_login_at = datetime.now(timezone.utc)

    await audit_svc.log(
        db, "user.login",
        org_id=user.org_id,
        user_id=user.id,
        ip_address=request.client.host if request.client else None,
    )
    await db.commit()

    tokens = _make_tokens(user)
    return LoginResponse(user=UserResponse.model_validate(user), tokens=tokens)


@router.post("/refresh", response_model=TokenResponse)
async def refresh_token(
    body: RefreshTokenRequest,
    db: AsyncSession = Depends(get_db),
):
    """Exchange a valid refresh token for a new access + refresh token pair."""
    try:
        payload = decode_token(body.refresh_token)
    except Exception:
        raise HTTPException(status_code=401, detail="Invalid or expired refresh token")

    if payload.get("type") != "refresh":
        raise HTTPException(status_code=401, detail="Not a refresh token")

    user_id = payload.get("sub")
    result = await db.execute(select(User).where(User.id == user_id))
    user: Optional[User] = result.scalar_one_or_none()

    if not user or not user.is_active:
        raise HTTPException(status_code=401, detail="User not found or inactive")

    return _make_tokens(user)


@router.post("/logout")
async def logout(
    request: Request,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Log out the current user (client-side token discard + server-side audit)."""
    await audit_svc.log(
        db, "user.logout",
        org_id=current_user.org_id,
        user_id=current_user.id,
        ip_address=request.client.host if request.client else None,
    )
    await db.commit()
    return {"message": "Logged out successfully"}


@router.post("/change-password")
async def change_password(
    body: ChangePasswordRequest,
    request: Request,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Change the authenticated user's password."""
    if not verify_password(body.current_password, current_user.hashed_password):
        raise HTTPException(status_code=400, detail="Current password is incorrect")

    current_user.hashed_password = hash_password(body.new_password)
    await audit_svc.log(
        db, "user.change_password",
        org_id=current_user.org_id,
        user_id=current_user.id,
        ip_address=request.client.host if request.client else None,
    )
    await db.commit()
    return {"message": "Password changed successfully"}


@router.get("/me", response_model=UserResponse)
async def get_me(current_user: User = Depends(get_current_user)):
    """Return the authenticated user's profile."""
    return UserResponse.model_validate(current_user)
