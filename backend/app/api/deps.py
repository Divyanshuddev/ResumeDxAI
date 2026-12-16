"""Shared FastAPI dependencies for authentication, ownership, rate limits, and subscriptions."""

from uuid import UUID

import jwt
from fastapi import Depends, HTTPException, Request, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import get_settings
from app.core.security import decode_access_token
from app.database.connection import get_db
from app.models import Subscription, User
from app.services.subscription_service import get_or_create_subscription, has_premium_access
from app.utils.rate_limit import client_rate_key, rate_limiter

bearer_scheme = HTTPBearer(auto_error=False)


async def get_current_user(
    request: Request,
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
    db: AsyncSession = Depends(get_db),
) -> User:
    settings = get_settings()
    token = credentials.credentials if credentials else request.cookies.get(settings.cookie_name)
    if not token:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication required.",
        )

    try:
        payload = decode_access_token(token)
        user_id = UUID(str(payload.get("sub")))
    except (jwt.PyJWTError, ValueError) as exc:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired session token.",
        ) from exc

    user = await db.scalar(select(User).where(User.id == user_id, User.is_active.is_(True)))
    if user is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Account not found or inactive.",
        )
    return user


async def require_premium_subscription(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> Subscription:
    """Enforce active 3-day free trial or active ₹29/month subscription on backend."""
    sub = await get_or_create_subscription(db, current_user)
    if not has_premium_access(sub):
        if sub.trial_start_date is None:
            raise HTTPException(
                status_code=status.HTTP_402_PAYMENT_REQUIRED,
                detail={
                    "code": "TRIAL_AVAILABLE",
                    "message": "Activate your 3-day free trial (₹0, no payment required) to use AI editing and PDF export.",
                    "subscription_status": sub.status,
                },
            )
        raise HTTPException(
            status_code=status.HTTP_402_PAYMENT_REQUIRED,
            detail={
                "code": "SUBSCRIPTION_REQUIRED",
                "message": "Your 3-day free trial or monthly period has ended. Subscribe for ₹29/month to continue AI editing and PDF export.",
                "subscription_status": sub.status,
            },
        )
    return sub


async def enforce_standard_rate_limit(
    request: Request,
    current_user: User = Depends(get_current_user),
) -> None:
    settings = get_settings()
    rate_limiter.check(
        client_rate_key(request, "api", str(current_user.id)),
        limit=settings.rate_limit_per_minute,
    )


async def enforce_ai_rate_limit(
    request: Request,
    current_user: User = Depends(get_current_user),
) -> None:
    settings = get_settings()
    rate_limiter.check(
        client_rate_key(request, "ai", str(current_user.id)),
        limit=settings.ai_rate_limit_per_minute,
    )
