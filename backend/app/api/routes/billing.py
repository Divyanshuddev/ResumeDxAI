"""Subscription, 3-day free trial, ₹29/month Razorpay checkout, webhook, and billing history routes."""

import json
from typing import Any

from fastapi import APIRouter, Depends, Header, Request
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_user
from app.database.connection import get_db
from app.models import User
from app.schemas import (
    CheckoutSessionRequest,
    PaymentTransactionOut,
    SubscriptionOut,
    TrialActivationRequest,
    VerifyPaymentRequest,
)
from app.services.subscription_service import (
    activate_free_trial,
    cancel_user_subscription,
    create_subscription_checkout,
    get_or_create_subscription,
    list_billing_history,
    process_razorpay_webhook,
    serialize_subscription,
    verify_and_activate_payment,
)

router = APIRouter(prefix="/billing", tags=["Billing & Subscriptions"])


@router.get("/subscription", response_model=SubscriptionOut)
async def get_subscription_status(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> SubscriptionOut:
    sub = await get_or_create_subscription(db, current_user)
    return serialize_subscription(sub)


@router.post("/trial/activate", response_model=SubscriptionOut)
async def start_free_trial(
    payload: TrialActivationRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> SubscriptionOut:
    sub = await activate_free_trial(db, current_user, payload)
    return serialize_subscription(sub)


@router.post("/checkout")
async def create_checkout(
    payload: CheckoutSessionRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    sub, order_result, tx = await create_subscription_checkout(
        db,
        current_user,
        payment_method=payload.payment_method,
        mandate_consent=payload.mandate_consent,
    )
    return {
        "subscription": serialize_subscription(sub).model_dump(mode="json"),
        "checkout": {
            "provider": order_result.provider,
            "mode": order_result.mode,
            "key_id": order_result.key_id,
            "order_id": order_result.order_id,
            "subscription_id": order_result.subscription_id,
            "amount_paise": order_result.amount_paise,
            "currency": order_result.currency,
            "supports_mandate": order_result.supports_mandate,
            "transaction_id": str(tx.id),
        },
    }


@router.post("/verify", response_model=SubscriptionOut)
async def verify_payment(
    payload: VerifyPaymentRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> SubscriptionOut:
    sub = await verify_and_activate_payment(db, current_user, payload)
    return serialize_subscription(sub)


@router.post("/retry", response_model=dict)
async def retry_failed_payment(
    payload: CheckoutSessionRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    sub, order_result, tx = await create_subscription_checkout(
        db,
        current_user,
        payment_method=payload.payment_method,
        mandate_consent=payload.mandate_consent,
    )
    return {
        "subscription": serialize_subscription(sub).model_dump(mode="json"),
        "checkout": {
            "provider": order_result.provider,
            "mode": order_result.mode,
            "key_id": order_result.key_id,
            "order_id": order_result.order_id,
            "subscription_id": order_result.subscription_id,
            "amount_paise": order_result.amount_paise,
            "currency": order_result.currency,
            "supports_mandate": order_result.supports_mandate,
            "transaction_id": str(tx.id),
        },
    }


@router.post("/cancel", response_model=SubscriptionOut)
async def cancel_subscription(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> SubscriptionOut:
    sub = await cancel_user_subscription(db, current_user)
    return serialize_subscription(sub)


@router.get("/history", response_model=list[PaymentTransactionOut])
async def billing_history(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> list[PaymentTransactionOut]:
    txs = await list_billing_history(db, current_user)
    return [PaymentTransactionOut.model_validate(tx) for tx in txs]


@router.post("/webhooks/razorpay")
async def razorpay_webhook(
    request: Request,
    x_razorpay_signature: str = Header(default=""),
    x_razorpay_event_id: str = Header(default=""),
    db: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    raw_body = await request.body()
    payload = json.loads(raw_body.decode("utf-8"))
    return await process_razorpay_webhook(
        db,
        raw_body=raw_body,
        signature=x_razorpay_signature,
        event_id=x_razorpay_event_id,
        payload=payload,
    )
