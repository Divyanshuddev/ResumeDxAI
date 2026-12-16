"""Authentication routes: register, login, logout, current profile."""

from datetime import timedelta

from fastapi import APIRouter, Depends, HTTPException, Request, Response, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_user
from app.core.config import get_settings
from app.core.security import create_access_token, hash_password, verify_password
from app.database.connection import get_db
from app.models import Subscription, User
from app.schemas import AuthResponse, LoginRequest, RegisterRequest, UserPublic
from app.services.subscription_service import MONTHLY_PRICE_PAISE, TRIAL_DAYS, utcnow
from app.utils.rate_limit import client_rate_key, rate_limiter

router = APIRouter(prefix="/auth", tags=["Authentication"])


def _set_auth_cookie(response: Response, token: str) -> None:
    settings = get_settings()
    response.set_cookie(
        key=settings.cookie_name,
        value=token,
        httponly=True,
        secure=settings.cookie_secure,
        samesite=settings.cookie_samesite,
        max_age=settings.access_token_expire_minutes * 60,
        path="/",
    )


@router.post("/register", response_model=AuthResponse, status_code=status.HTTP_201_CREATED)
async def register(
    payload: RegisterRequest,
    request: Request,
    response: Response,
    db: AsyncSession = Depends(get_db),
) -> AuthResponse:
    rate_limiter.check(client_rate_key(request, "auth_register"), limit=15)
    normalized_email = payload.email.strip().lower()
    existing = await db.scalar(select(User).where(User.email == normalized_email))
    if existing is not None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="An account with this email already exists.",
        )

    user = User(
        full_name=payload.full_name.strip(),
        email=normalized_email,
        hashed_password=hash_password(payload.password),
        is_active=True,
    )
    db.add(user)
    await db.flush()

    now = utcnow()
    if payload.start_free_trial:
        sub = Subscription(
            user_id=user.id,
            status="trialing",
            plan_code="monthly_29_inr",
            monthly_price_paise=MONTHLY_PRICE_PAISE,
            currency="INR",
            trial_start_date=now,
            trial_end_date=now + timedelta(days=TRIAL_DAYS),
            next_billing_date=None,
            provider="razorpay",
            mandate_consent_given=False,
        )
    else:
        sub = Subscription(
            user_id=user.id,
            status="expired",
            plan_code="monthly_29_inr",
            monthly_price_paise=MONTHLY_PRICE_PAISE,
            currency="INR",
            provider="razorpay",
            mandate_consent_given=False,
        )
    db.add(sub)
    await db.commit()
    await db.refresh(user)

    token = create_access_token(str(user.id), {"email": user.email})
    _set_auth_cookie(response, token)
    return AuthResponse(user=UserPublic.model_validate(user), access_token=token)


@router.post("/login", response_model=AuthResponse)
async def login(
    payload: LoginRequest,
    request: Request,
    response: Response,
    db: AsyncSession = Depends(get_db),
) -> AuthResponse:
    rate_limiter.check(client_rate_key(request, "auth_login"), limit=20)
    normalized_email = payload.email.strip().lower()
    user = await db.scalar(select(User).where(User.email == normalized_email))
    if user is None or not verify_password(payload.password, user.hashed_password):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password.",
        )
    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Account is deactivated.",
        )

    token = create_access_token(str(user.id), {"email": user.email})
    _set_auth_cookie(response, token)
    return AuthResponse(user=UserPublic.model_validate(user), access_token=token)


@router.post("/logout", status_code=status.HTTP_200_OK)
async def logout(response: Response) -> dict[str, str]:
    settings = get_settings()
    response.delete_cookie(key=settings.cookie_name, path="/")
    return {"message": "Logged out successfully."}


@router.get("/me", response_model=UserPublic)
async def me(current_user: User = Depends(get_current_user)) -> UserPublic:
    return UserPublic.model_validate(current_user)
