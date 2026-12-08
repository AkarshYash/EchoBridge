"""
Pytest configuration and shared fixtures for CTT Enterprise backend tests.
"""
import os
import pytest
import pytest_asyncio
from httpx import AsyncClient, ASGITransport
from sqlalchemy.ext.asyncio import create_async_engine, async_sessionmaker, AsyncSession
from unittest.mock import MagicMock, patch

# ── Environment must be set BEFORE importing app modules ──────────────────────
os.environ["DATABASE_URL"] = "sqlite+aiosqlite:///./test_ctt.db"
os.environ["JWT_SECRET_KEY"] = "test-secret-key-for-ctt-testing-only-32chars!!"
os.environ["S3_BUCKET"] = "test-bucket"
os.environ["S3_ACCESS_KEY"] = "test-key"
os.environ["S3_SECRET_KEY"] = "test-secret"
os.environ["ENVIRONMENT"] = "testing"

# Now safe to import app
from app.main import app  # noqa: E402
from app.database import get_db  # noqa: E402
from app.models.base import Base  # noqa: E402

# ── Test database ──────────────────────────────────────────────────────────────
TEST_DB_URL = "sqlite+aiosqlite:///./test_ctt.db"

test_engine = create_async_engine(
    TEST_DB_URL,
    connect_args={"check_same_thread": False},
)
TestSessionLocal = async_sessionmaker(
    test_engine, class_=AsyncSession, expire_on_commit=False
)

# ── S3 mock shared across all tests ───────────────────────────────────────────
mock_s3 = MagicMock()
mock_s3.generate_upload_url.return_value = "https://s3.example.com/presigned-upload"
mock_s3.generate_download_url.return_value = "https://s3.example.com/presigned-download"
mock_s3.generate_streaming_url.return_value = "https://s3.example.com/presigned-stream"
mock_s3.check_file_exists.return_value = True
mock_s3.delete_file.return_value = True


# ── Fixtures ──────────────────────────────────────────────────────────────────

@pytest_asyncio.fixture(scope="session")
async def setup_db():
    """Create all tables once per test session, drop them after."""
    async with test_engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    yield
    async with test_engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)
    await test_engine.dispose()
    # clean up db file
    import os as _os
    try:
        _os.remove("./test_ctt.db")
    except FileNotFoundError:
        pass


@pytest_asyncio.fixture
async def db_session(setup_db):
    """Provide a fresh session that always rolls back after each test."""
    async with TestSessionLocal() as session:
        yield session
        await session.rollback()


@pytest_asyncio.fixture
async def client(db_session):
    """HTTP test client with DB overridden and S3 mocked."""
    async def _override_get_db():
        yield db_session

    app.dependency_overrides[get_db] = _override_get_db

    # Patch s3_client wherever it is used
    with patch("app.utils.s3.s3_client", mock_s3), \
         patch("app.services.retention.s3_client", mock_s3):
        # Patch the lazy getter in recordings router
        import app.routers.recordings as _rec_router
        _rec_router._get_s3 = lambda: mock_s3  # type: ignore

        async with AsyncClient(
            transport=ASGITransport(app=app),
            base_url="http://test",
        ) as ac:
            yield ac

    app.dependency_overrides.clear()


# ── Shared helper functions ────────────────────────────────────────────────────

async def register_org(client: AsyncClient, slug: str = "test-co") -> dict:
    resp = await client.post("/api/v1/auth/register", json={
        "organization_name": "Test Company",
        "organization_slug": slug,
        "admin_email": f"admin@{slug}.com",
        "admin_password": "Password123!",
        "admin_full_name": "Test Admin",
    })
    assert resp.status_code == 201, resp.text
    return resp.json()


async def login(client: AsyncClient, email: str, password: str) -> str:
    resp = await client.post("/api/v1/auth/login", json={
        "email": email,
        "password": password,
    })
    assert resp.status_code == 200, resp.text
    return resp.json()["tokens"]["access_token"]
