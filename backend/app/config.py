"""
Application configuration — loaded from .env file or environment variables.
All S3/secret fields have safe dev defaults so the server starts without
a full production config file.
"""
from functools import lru_cache
from typing import List
from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    # ── Application ───────────────────────────────────────────────────────────
    app_name: str = "CTT Enterprise"
    app_version: str = "1.0.0"
    debug: bool = Field(default=True)
    environment: str = Field(default="development")

    # ── API ───────────────────────────────────────────────────────────────────
    api_v1_prefix: str = "/api/v1"
    backend_host: str = Field(default="0.0.0.0")
    backend_port: int = Field(default=8000)

    # ── CORS ──────────────────────────────────────────────────────────────────
    backend_cors_origins: List[str] = Field(
        default=["http://localhost:3000", "http://localhost:5173", "http://127.0.0.1:5173"]
    )

    @field_validator("backend_cors_origins", mode="before")
    @classmethod
    def parse_cors_origins(cls, v):
        if isinstance(v, str):
            return [o.strip() for o in v.split(",")]
        return v

    # ── Database ──────────────────────────────────────────────────────────────
    # Defaults to SQLite so the server starts without PostgreSQL
    database_url: str = Field(
        default="sqlite+aiosqlite:///./ctt_dev.db"
    )
    database_echo: bool = Field(default=False)

    # ── JWT ───────────────────────────────────────────────────────────────────
    jwt_secret_key: str = Field(
        default="dev-secret-change-in-production-must-be-32-chars-min"
    )
    jwt_algorithm: str = Field(default="HS256")
    jwt_access_token_expire_minutes: int = Field(default=60)
    jwt_refresh_token_expire_days: int = Field(default=7)

    # ── S3 / MinIO ────────────────────────────────────────────────────────────
    s3_endpoint: str = Field(default="http://localhost:9000")
    s3_bucket: str = Field(default="ctt-recordings")
    s3_region: str = Field(default="us-east-1")
    s3_access_key: str = Field(default="minioadmin")
    s3_secret_key: str = Field(default="minioadmin")
    s3_presigned_url_expire_seconds: int = Field(default=3600)

    # ── Redis ─────────────────────────────────────────────────────────────────
    redis_url: str = Field(default="redis://localhost:6379/0")
    redis_cache_ttl_seconds: int = Field(default=300)

    # ── Security ──────────────────────────────────────────────────────────────
    password_min_length: int = Field(default=8)
    max_login_attempts: int = Field(default=5)
    lockout_duration_minutes: int = Field(default=15)

    # ── Rate Limiting ─────────────────────────────────────────────────────────
    rate_limit_enabled: bool = Field(default=False)
    rate_limit_requests_per_minute: int = Field(default=120)

    # ── File Upload ───────────────────────────────────────────────────────────
    max_upload_size_mb: int = Field(default=500)
    allowed_audio_extensions: List[str] = Field(
        default=[".ogg", ".m4a", ".mp3", ".wav", ".aac", ".opus"]
    )

    # ── Retention ─────────────────────────────────────────────────────────────
    default_retention_days: int = Field(default=90)
    retention_check_interval_hours: int = Field(default=24)
    audit_log_retention_days: int = Field(default=365)

    # ── Upload Retry ──────────────────────────────────────────────────────────
    upload_retry_max_attempts: int = Field(default=5)
    upload_retry_backoff_seconds: int = Field(default=60)

    @property
    def max_upload_size_bytes(self) -> int:
        return self.max_upload_size_mb * 1024 * 1024


@lru_cache()
def get_settings() -> Settings:
    return Settings()


settings = get_settings()
