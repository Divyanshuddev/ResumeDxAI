"""Application configuration and startup validation."""

from functools import lru_cache
from typing import Literal
from urllib.parse import parse_qsl, urlencode, urlparse, urlunparse

from pydantic import Field, field_validator, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


def normalize_asyncpg_url(value: str) -> str:
    """Normalize PostgreSQL URLs (including Neon pooled/direct URLs) for asyncpg."""
    if not value:
        return value
    if value.startswith("postgres://"):
        value = value.replace("postgres://", "postgresql+asyncpg://", 1)
    elif value.startswith("postgresql://") and "+asyncpg" not in value:
        value = value.replace("postgresql://", "postgresql+asyncpg://", 1)

    parsed = urlparse(value)
    if parsed.query:
        params = [
            (k, v)
            for k, v in parse_qsl(parsed.query, keep_blank_values=True)
            if k.lower() not in {"channel_binding", "sslmode"}
        ]
        value = urlunparse(parsed._replace(query=urlencode(params)))
    return value


class Settings(BaseSettings):
    """Typed environment settings loaded from environment or .env/.env.local."""

    model_config = SettingsConfigDict(
        env_file=(".env", "../.env", ".env.local", "../.env.local"),
        env_file_encoding="utf-8",
        extra="ignore",
        case_sensitive=False,
    )

    app_name: str = "ResumeDxAI"
    environment: Literal["development", "test", "production"] = "development"
    debug: bool = False
    api_prefix: str = "/api/v1"

    # Security & JWT
    secret_key: str = Field(default="dev-only-change-in-production-min-32-chars", min_length=16)
    jwt_algorithm: str = "HS256"
    access_token_expire_minutes: int = 60 * 24 * 7  # 7 days
    cookie_name: str = "resumedxai_session"
    cookie_secure: bool = False
    cookie_samesite: Literal["lax", "strict", "none"] = "lax"

    # Database
    database_url: str = "postgresql+asyncpg://postgres:postgres@localhost:5432/resumedxai"
    database_url_unpooled: str = ""
    db_pool_size: int = 10
    db_max_overflow: int = 20

    # CORS / Frontend
    frontend_url: str = "http://localhost:3000"
    allowed_origins: str = ""

    # AI Provider
    ai_provider: Literal[
        "openai",
        "openrouter",
        "anthropic",
        "gemini",
        "openai_compatible",
        "deterministic",
    ] = "deterministic"
    ai_api_key: str = ""
    ai_model: str = "gpt-4o-mini"
    ai_base_url: str = ""
    ai_timeout_seconds: float = 45.0

    # Private Object Storage (S3/R2 compatible; no permanent local disk storage in production)
    storage_provider: Literal["memory_dev", "s3", "r2"] = "memory_dev"
    storage_bucket: str = ""
    storage_access_key: str = ""
    storage_secret_key: str = ""
    storage_endpoint_url: str = ""
    storage_region: str = "auto"

    # Uploads & PDF
    max_upload_size_bytes: int = 10 * 1024 * 1024  # 10 MB
    rate_limit_per_minute: int = 90
    ai_rate_limit_per_minute: int = 25

    # Billing / Razorpay (3-day free trial, then ₹29/month INR)
    payment_provider: Literal["razorpay", "mock_dev"] = "razorpay"
    razorpay_key_id: str = ""
    razorpay_key_secret: str = ""
    razorpay_webhook_secret: str = ""
    razorpay_plan_id: str = ""
    trial_days: int = 3
    monthly_price_paise: int = 2900  # ₹29.00 INR
    currency: str = "INR"

    @field_validator("database_url", "database_url_unpooled", mode="before")
    @classmethod
    def normalize_database_url(cls, value: str) -> str:
        """Ensure asyncpg driver prefix and strip libpq-only params for SQLAlchemy asyncpg."""
        return normalize_asyncpg_url(value)

    @model_validator(mode="after")
    def validate_production_settings(self) -> "Settings":
        """Enforce strict production invariants without hardcoding secrets."""
        if self.environment == "production":
            if (
                not self.secret_key
                or self.secret_key.startswith("dev-only")
                or len(self.secret_key) < 32
            ):
                raise ValueError("SECRET_KEY must be a strong >=32 char secret in production.")
            if not self.frontend_url or "localhost" in self.frontend_url:
                raise ValueError("FRONTEND_URL must point to the deployed domain in production.")
            if self.storage_provider in ("s3", "r2"):
                if not self.storage_bucket or not self.storage_access_key or not self.storage_secret_key:
                    raise ValueError(
                        "STORAGE_BUCKET, STORAGE_ACCESS_KEY, and STORAGE_SECRET_KEY are required when STORAGE_PROVIDER is s3 or r2."
                    )
        return self

    @property
    def cors_origins(self) -> list[str]:
        origins = [o.strip().rstrip("/") for o in self.allowed_origins.split(",") if o.strip()]
        if self.frontend_url:
            base = self.frontend_url.strip().rstrip("/")
            if base and base not in origins:
                origins.append(base)
        return origins

    @property
    def sync_database_url(self) -> str:
        """Return psycopg URL for Alembic offline/sync usage if needed."""
        url = self.database_url.replace("postgresql+asyncpg://", "postgresql+psycopg://", 1)
        if "neon.tech" in url and "sslmode=" not in url:
            sep = "&" if "?" in url else "?"
            url = f"{url}{sep}sslmode=require"
        return url


@lru_cache
def get_settings() -> Settings:
    """Return cached settings singleton."""
    return Settings()
