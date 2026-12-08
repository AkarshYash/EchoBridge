"""
Application configuration and environment settings
"""
from functools import lru_cache
from typing import List, Optional
from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Application settings loaded from environment variables"""
    
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore"
    )
    
    # Application
    app_name: str = "CTT Enterprise"
    app_version: str = "1.0.0"
    debug: bool = Field(default=False, description="Debug mode")
    environment: str = Field(default="production", description="Environment: development, staging, production")
    
    # API
    api_v1_prefix: str = "/api/v1"
    backend_host: str = Field(default="0.0.0.0", description="Backend bind address")
    backend_port: int = Field(default=8000, description="Backend bind port")
    
    # CORS
    backend_cors_origins: List[str] = Field(
        default=["http://localhost:3000", "http://localhost:5173"],
        description="Allowed CORS origins"
    )
    
    @field_validator("backend_cors_origins", mode="before")
    @classmethod
    def parse_cors_origins(cls, v):
        if isinstance(v, str):
            return [origin.strip() for origin in v.split(",")]
        return v
    
    # Database
    database_url: str = Field(
        default="postgresql+asyncpg://ctt:ctt@localhost:5432/ctt",
        description="PostgreSQL connection string"
    )
    database_echo: bool = Field(default=False, description="Echo SQL queries")
    
    # JWT Authentication
    jwt_secret_key: str = Field(..., description="JWT secret key (generate with: openssl rand -hex 32)")
    jwt_algorithm: str = Field(default="HS256", description="JWT algorithm")
    jwt_access_token_expire_minutes: int = Field(default=15, description="Access token expiry (minutes)")
    jwt_refresh_token_expire_days: int = Field(default=7, description="Refresh token expiry (days)")
    
    # S3 Storage
    s3_endpoint: str = Field(default="https://s3.amazonaws.com", description="S3 endpoint URL")
    s3_bucket: str = Field(..., description="S3 bucket name")
    s3_region: str = Field(default="us-east-1", description="S3 region")
    s3_access_key: str = Field(..., description="S3 access key ID")
    s3_secret_key: str = Field(..., description="S3 secret access key")
    s3_presigned_url_expire_seconds: int = Field(default=3600, description="Presigned URL expiry (seconds)")
    
    # Redis
    redis_url: str = Field(default="redis://localhost:6379/0", description="Redis connection string")
    redis_cache_ttl_seconds: int = Field(default=300, description="Default cache TTL (seconds)")
    
    # Security
    password_min_length: int = Field(default=8, description="Minimum password length")
    max_login_attempts: int = Field(default=5, description="Max failed login attempts before lockout")
    lockout_duration_minutes: int = Field(default=15, description="Account lockout duration (minutes)")
    
    # Rate Limiting
    rate_limit_enabled: bool = Field(default=True, description="Enable rate limiting")
    rate_limit_requests_per_minute: int = Field(default=60, description="Max requests per minute per IP")
    
    # File Upload
    max_upload_size_mb: int = Field(default=500, description="Max file upload size (MB)")
    allowed_audio_extensions: List[str] = Field(
        default=[".ogg", ".m4a", ".mp3", ".wav", ".aac", ".opus"],
        description="Allowed audio file extensions"
    )
    
    # Retention
    default_retention_days: int = Field(default=90, description="Default recording retention (days)")
    retention_check_interval_hours: int = Field(default=24, description="Retention policy check interval (hours)")
    
    # Audit Logging
    audit_log_retention_days: int = Field(default=365, description="Audit log retention (days)")
    
    # Worker Settings
    upload_retry_max_attempts: int = Field(default=5, description="Max upload retry attempts")
    upload_retry_backoff_seconds: int = Field(default=60, description="Upload retry backoff (seconds)")
    
    @property
    def max_upload_size_bytes(self) -> int:
        """Convert max upload size to bytes"""
        return self.max_upload_size_mb * 1024 * 1024


@lru_cache()
def get_settings() -> Settings:
    """
    Get cached settings instance.
    Uses lru_cache to ensure settings are only loaded once.
    """
    return Settings()


# Convenience export
settings = get_settings()
