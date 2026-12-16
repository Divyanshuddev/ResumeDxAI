"""Shared async pytest fixtures backed by real PostgreSQL 16 (resumedxai_test)."""

import os
from collections.abc import AsyncGenerator

import pytest_asyncio
from httpx import ASGITransport, AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

# Configure test settings BEFORE importing app modules
os.environ["ENVIRONMENT"] = "test"
os.environ["DATABASE_URL"] = "postgresql+asyncpg://postgres@/resumedxai_test?host=/tmp&port=55433"
os.environ["DATABASE_URL_UNPOOLED"] = ""
os.environ["SECRET_KEY"] = "test-secret-key-at-least-32-characters-long"
os.environ["AI_PROVIDER"] = "deterministic"
os.environ["AI_API_KEY"] = ""
os.environ["PAYMENT_PROVIDER"] = "mock_dev"
os.environ["RAZORPAY_KEY_SECRET"] = "test-razorpay-key-secret"
os.environ["RAZORPAY_WEBHOOK_SECRET"] = "test-razorpay-webhook-secret"
os.environ["STORAGE_PROVIDER"] = "memory_dev"

from app.core.config import get_settings  # noqa: E402

get_settings.cache_clear()

from app.database.connection import Base, dispose_engine, get_engine, get_session_factory  # noqa: E402
from app.main import app  # noqa: E402
from app.services.template_catalog import seed_templates  # noqa: E402
from app.utils.rate_limit import rate_limiter  # noqa: E402


@pytest_asyncio.fixture(scope="function")
async def db_setup() -> AsyncGenerator[None, None]:
    """Create clean PostgreSQL schema before each test and tear down afterwards."""
    rate_limiter.reset()
    engine = get_engine()
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)
        await conn.run_sync(Base.metadata.create_all)
    async with get_session_factory()() as session:
        await seed_templates(session)
    yield
    await dispose_engine()


@pytest_asyncio.fixture(scope="function")
async def db_session(db_setup: None) -> AsyncGenerator[AsyncSession, None]:
    async with get_session_factory()() as session:
        yield session


@pytest_asyncio.fixture(scope="function")
async def client(db_setup: None) -> AsyncGenerator[AsyncClient, None]:
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://testserver") as ac:
        yield ac


async def register_and_login(
    client: AsyncClient,
    *,
    email: str = "alex@example.com",
    password: str = "StrongPass!123",
    full_name: str = "Alex Johnson",
    start_free_trial: bool = True,
) -> tuple[dict, str]:
    resp = await client.post(
        "/api/v1/auth/register",
        json={
            "full_name": full_name,
            "email": email,
            "password": password,
            "start_free_trial": start_free_trial,
        },
    )
    assert resp.status_code == 201, resp.text
    data = resp.json()
    return data["user"], data["access_token"]


async def activate_trial(client: AsyncClient, token: str) -> dict:
    resp = await client.post(
        "/api/v1/billing/trial/activate",
        headers={"Authorization": f"Bearer {token}"},
        json={
            "consent_to_terms_and_renewal": True,
            "preferred_payment_method": "manual_after_trial",
        },
    )
    assert resp.status_code == 200, resp.text
    return resp.json()
