"""
CTT Enterprise — FastAPI application entry point
"""
from contextlib import asynccontextmanager
from fastapi import FastAPI, Request, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from sqlalchemy.exc import SQLAlchemyError
import logging
import time

from .config import settings
from .database import init_db, close_db
from .routers import auth, devices, recordings, employees, organizations, admin

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s  %(levelname)-8s  %(name)s — %(message)s",
)
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info("🚀 Starting %s v%s [%s]", settings.app_name, settings.app_version, settings.environment)
    # Always create tables on startup in dev; in prod use `alembic upgrade head`
    if settings.environment in ("development", "testing"):
        await init_db()
        logger.info("✅ Database tables ready")
    yield
    logger.info("🛑 Shutting down")
    await close_db()


app = FastAPI(
    title=settings.app_name,
    version=settings.app_version,
    description=(
        "CTT Enterprise — Secure enterprise call recording platform. "
        "Records calls on employee Android phones and makes them available "
        "to administrators through this API and the React dashboard."
    ),
    docs_url="/api/docs",
    redoc_url="/api/redoc",
    openapi_url="/api/openapi.json",
    lifespan=lifespan,
)

# ── CORS ──────────────────────────────────────────────────────────────────────
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.backend_cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
    expose_headers=["X-Total-Count", "X-Process-Time"],
)


# ── Timing middleware ─────────────────────────────────────────────────────────
@app.middleware("http")
async def timing_middleware(request: Request, call_next):
    start = time.perf_counter()
    response = await call_next(request)
    response.headers["X-Process-Time"] = f"{(time.perf_counter() - start) * 1000:.1f}ms"
    return response


# ── Error handlers ────────────────────────────────────────────────────────────
@app.exception_handler(SQLAlchemyError)
async def db_error_handler(request: Request, exc: SQLAlchemyError):
    logger.error("Database error: %s", exc)
    return JSONResponse(status_code=500, content={"detail": "Database error"})


@app.exception_handler(Exception)
async def general_error_handler(request: Request, exc: Exception):
    logger.error("Unhandled error: %s", exc, exc_info=True)
    return JSONResponse(status_code=500, content={"detail": "Internal server error"})


# ── Health / root ─────────────────────────────────────────────────────────────
@app.get("/health", tags=["System"])
async def health():
    return {"status": "healthy", "app": settings.app_name, "version": settings.app_version}


@app.get("/", tags=["System"])
async def root():
    return {
        "app": settings.app_name,
        "version": settings.app_version,
        "docs": "http://localhost:8000/api/docs",
        "dashboard": "http://localhost:5173",
    }


# ── Routers ───────────────────────────────────────────────────────────────────
pfx = settings.api_v1_prefix
app.include_router(auth.router,          prefix=f"{pfx}/auth",          tags=["Auth"])
app.include_router(devices.router,       prefix=f"{pfx}/devices",       tags=["Devices"])
app.include_router(recordings.router,    prefix=f"{pfx}/recordings",    tags=["Recordings"])
app.include_router(employees.router,     prefix=f"{pfx}/employees",     tags=["Employees"])
app.include_router(organizations.router, prefix=f"{pfx}/organizations", tags=["Organizations"])
app.include_router(admin.router,         prefix=f"{pfx}/admin",         tags=["Admin"])
