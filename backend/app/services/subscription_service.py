"""Subscription lifecycle, trial activation, ₹29/month renewals, webhooks, and access control."""

from datetime import UTC, datetime, timedelta
from typing import Any

from fastapi import HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import get_settings
from app.models import PaymentTransaction, Subscription, User, WebhookEvent
from app.schemas import SubscriptionOut, TrialActivationRequest, VerifyPaymentRequest
from app.services.payment_service import CheckoutOrderResult, get_payment_provider

MONTHLY_PERIOD_DAYS = 30
TRIAL_DAYS = 3
MONTHLY_PRICE_PAISE = 2900


def utcnow() -> datetime:
    return datetime.now(UTC)


def has_premium_access(subscription: Subscription | None, now: datetime | None = None) -> bool:
    """Enforce backend subscription access: only active trialing or active paid period."""
    if subscription is None:
        return False
    ref = now or utcnow()
    if subscription.status == "trialing":
        return bool(subscription.trial_end_date and ref < subscription.trial_end_date)
    if subscription.status == "active":
        if subscription.current_billing_period_end is None:
            return True
        return ref < subscription.current_billing_period_end
    return False


async def sync_subscription_expiration(
    db: AsyncSession, subscription: Subscription, now: datetime | None = None
) -> Subscription:
    """Transition expired trials or unpaid elapsed billing cycles accurately without deleting data."""
    ref = now or utcnow()
    dirty = False

    if (
        subscription.status == "trialing"
        and subscription.trial_end_date is not None
        and ref >= subscription.trial_end_date
    ):
        subscription.status = "expired"
        dirty = True
    elif (
        subscription.status == "active"
        and subscription.current_billing_period_end is not None
        and ref >= subscription.current_billing_period_end
    ):
        subscription.status = "past_due"
        dirty = True

    if dirty:
        await db.commit()
        await db.refresh(subscription)
    return subscription


def serialize_subscription(subscription: Subscription, now: datetime | None = None) -> SubscriptionOut:
    ref = now or utcnow()
    remaining_seconds = 0
    if subscription.status == "trialing" and subscription.trial_end_date:
        remaining_seconds = max(0, int((subscription.trial_end_date - ref).total_seconds()))

    settings = get_settings()
    supports_mandate = bool(settings.razorpay_plan_id and settings.razorpay_key_id)

    disclosure = (
        "3-day free trial (₹0, no payment required). After 3 days end, subscribe for ₹29/month (INR) to continue AI editing and PDF export. "
        + (
            "Recurring autopay mandate via Razorpay applies only if you explicitly authorize it."
            if supports_mandate
            else "No automatic charge occurs when your 3-day trial expires—you only pay ₹29/month if you choose to subscribe."
        )
    )

    return SubscriptionOut(
        id=subscription.id,
        user_id=subscription.user_id,
        status=subscription.status,  # type: ignore[arg-type]
        plan_name="ResumeDxAI Pro",
        monthly_price_inr=29,
        monthly_price_paise=subscription.monthly_price_paise,
        currency=subscription.currency,
        trial_days=TRIAL_DAYS,
        trial_start_date=subscription.trial_start_date,
        trial_end_date=subscription.trial_end_date,
        trial_remaining_seconds=remaining_seconds,
        subscription_start_date=subscription.subscription_start_date,
        current_billing_period_start=subscription.current_billing_period_start,
        current_billing_period_end=subscription.current_billing_period_end,
        provider=subscription.provider,
        provider_subscription_id=subscription.provider_subscription_id,
        mandate_consent_given=subscription.mandate_consent_given,
        last_successful_payment_at=subscription.last_successful_payment_at,
        next_billing_date=subscription.next_billing_date,
        cancellation_date=subscription.cancellation_date,
        has_premium_access=has_premium_access(subscription, ref),
        requires_manual_checkout_on_expiry=not supports_mandate,
        disclosure_text=disclosure,
    )


async def get_or_create_subscription(db: AsyncSession, user: User) -> Subscription:
    sub = await db.scalar(select(Subscription).where(Subscription.user_id == user.id))
    if sub is None:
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
        await db.refresh(sub)
    else:
        sub = await sync_subscription_expiration(db, sub)
    return sub


async def activate_free_trial(
    db: AsyncSession, user: User, payload: TrialActivationRequest
) -> Subscription:
    """Start a 3-day ₹0 free trial only after explicit user consent and never charge during trial."""
    if not payload.consent_to_terms_and_renewal:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Explicit consent to the 3-day free trial and ₹29/month pricing terms is required.",
        )

    sub = await db.scalar(select(Subscription).where(Subscription.user_id == user.id))
    now = utcnow()
    if sub is not None:
        sub = await sync_subscription_expiration(db, sub, now)
        if sub.trial_start_date is not None:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Free trial has already been used for this account. Please subscribe for ₹29/month.",
            )
    else:
        sub = Subscription(
            user_id=user.id,
            plan_code="monthly_29_inr",
            monthly_price_paise=MONTHLY_PRICE_PAISE,
            currency="INR",
            provider="razorpay",
        )
        db.add(sub)

    trial_end = now + timedelta(days=TRIAL_DAYS)
    sub.status = "trialing"
    sub.trial_start_date = now
    sub.trial_end_date = trial_end
    sub.next_billing_date = trial_end if payload.preferred_payment_method != "manual_after_trial" else None
    sub.mandate_consent_given = payload.preferred_payment_method != "manual_after_trial"
    sub.mandate_consent_at = now if sub.mandate_consent_given else None
    sub.cancellation_date = None

    await db.commit()
    await db.refresh(sub)
    return sub


async def create_subscription_checkout(
    db: AsyncSession, user: User, payment_method: str, mandate_consent: bool
) -> tuple[Subscription, CheckoutOrderResult, PaymentTransaction]:
    """Create a ₹29 INR checkout order or Razorpay subscription for initial payment or retry."""
    sub = await get_or_create_subscription(db, user)
    provider = get_payment_provider()
    order_result = await provider.create_checkout_order(
        user_id=str(user.id),
        user_email=user.email,
        amount_paise=MONTHLY_PRICE_PAISE,
        currency="INR",
        payment_method=payment_method,
        mandate_consent=mandate_consent,
    )

    if order_result.subscription_id:
        sub.provider_subscription_id = order_result.subscription_id
    if mandate_consent:
        sub.mandate_consent_given = True
        sub.mandate_consent_at = utcnow()

    tx = PaymentTransaction(
        subscription_id=sub.id,
        user_id=user.id,
        provider=order_result.provider,
        provider_order_id=order_result.order_id,
        provider_subscription_id=order_result.subscription_id,
        amount_paise=MONTHLY_PRICE_PAISE,
        currency="INR",
        status="created",
        payment_method=payment_method,
    )
    db.add(tx)
    await db.commit()
    await db.refresh(sub)
    await db.refresh(tx)
    return sub, order_result, tx


async def verify_and_activate_payment(
    db: AsyncSession, user: User, payload: VerifyPaymentRequest
) -> Subscription:
    """Verify Razorpay cryptographic signature server-side before activating ₹29/month subscription."""
    sub = await get_or_create_subscription(db, user)
    provider = get_payment_provider()

    verified = provider.verify_checkout_signature(
        payment_id=payload.razorpay_payment_id,
        order_id=payload.razorpay_order_id,
        subscription_id=payload.razorpay_subscription_id,
        signature=payload.razorpay_signature,
    )
    if not verified:
        tx = PaymentTransaction(
            subscription_id=sub.id,
            user_id=user.id,
            provider="razorpay",
            provider_payment_id=payload.razorpay_payment_id,
            provider_order_id=payload.razorpay_order_id,
            provider_subscription_id=payload.razorpay_subscription_id,
            amount_paise=MONTHLY_PRICE_PAISE,
            currency="INR",
            status="failed",
            failure_reason="Signature verification failed",
            payment_method=payload.payment_method,
        )
        db.add(tx)
        sub.status = "payment_failed"
        await db.commit()
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Payment signature verification failed. Subscription was not activated.",
        )

    now = utcnow()
    period_end = now + timedelta(days=MONTHLY_PERIOD_DAYS)

    existing_tx = None
    if payload.razorpay_order_id:
        existing_tx = await db.scalar(
            select(PaymentTransaction).where(
                PaymentTransaction.user_id == user.id,
                PaymentTransaction.provider_order_id == payload.razorpay_order_id,
            )
        )

    if existing_tx is not None:
        existing_tx.provider_payment_id = payload.razorpay_payment_id
        existing_tx.status = "captured"
        existing_tx.payment_method = payload.payment_method
        existing_tx.paid_at = now
        existing_tx.failure_reason = None
    else:
        db.add(
            PaymentTransaction(
                subscription_id=sub.id,
                user_id=user.id,
                provider="razorpay",
                provider_payment_id=payload.razorpay_payment_id,
                provider_order_id=payload.razorpay_order_id,
                provider_subscription_id=payload.razorpay_subscription_id,
                amount_paise=MONTHLY_PRICE_PAISE,
                currency="INR",
                status="captured",
                payment_method=payload.payment_method,
                paid_at=now,
            )
        )

    sub.status = "active"
    sub.subscription_start_date = sub.subscription_start_date or now
    sub.current_billing_period_start = now
    sub.current_billing_period_end = period_end
    sub.last_successful_payment_at = now
    sub.next_billing_date = period_end
    sub.cancellation_date = None
    if payload.razorpay_subscription_id:
        sub.provider_subscription_id = payload.razorpay_subscription_id

    await db.commit()
    await db.refresh(sub)
    return sub


async def cancel_user_subscription(db: AsyncSession, user: User) -> Subscription:
    """Cancel active or trialing subscription cleanly without deleting resumes."""
    sub = await get_or_create_subscription(db, user)
    if sub.provider_subscription_id:
        provider = get_payment_provider()
        await provider.cancel_remote_subscription(sub.provider_subscription_id)

    now = utcnow()
    sub.status = "cancelled"
    sub.cancellation_date = now
    sub.next_billing_date = None
    await db.commit()
    await db.refresh(sub)
    return sub


async def process_razorpay_webhook(
    db: AsyncSession,
    *,
    raw_body: bytes,
    signature: str,
    event_id: str,
    payload: dict[str, Any],
) -> dict[str, Any]:
    """Verify Razorpay webhook signature and handle billing events idempotently."""
    provider = get_payment_provider()
    if not provider.verify_webhook_signature(raw_body, signature):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid webhook signature.",
        )

    event_type = str(payload.get("event", "unknown"))
    resolved_event_id = event_id or str(payload.get("payload", {}).get("payment", {}).get("entity", {}).get("id", ""))
    if not resolved_event_id:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Missing webhook event id.")

    existing = await db.scalar(select(WebhookEvent).where(WebhookEvent.event_id == resolved_event_id))
    if existing is not None:
        return {"status": "ok", "duplicate": True, "event_id": resolved_event_id}

    webhook_record = WebhookEvent(
        provider="razorpay",
        event_id=resolved_event_id,
        event_type=event_type,
        payload=payload,
        status="processed",
    )
    db.add(webhook_record)

    payment_entity = payload.get("payload", {}).get("payment", {}).get("entity", {}) or {}
    sub_entity = payload.get("payload", {}).get("subscription", {}).get("entity", {}) or {}
    provider_sub_id = sub_entity.get("id") or payment_entity.get("subscription_id")
    provider_order_id = payment_entity.get("order_id")
    provider_payment_id = payment_entity.get("id")
    notes = (sub_entity.get("notes") or {}) | (payment_entity.get("notes") or {})

    sub: Subscription | None = None
    if provider_sub_id:
        sub = await db.scalar(
            select(Subscription).where(Subscription.provider_subscription_id == provider_sub_id)
        )
    if sub is None and provider_order_id:
        tx = await db.scalar(
            select(PaymentTransaction).where(PaymentTransaction.provider_order_id == provider_order_id)
        )
        if tx is not None:
            sub = await db.scalar(select(Subscription).where(Subscription.id == tx.subscription_id))
    if sub is None and notes.get("user_id"):
        sub = await db.scalar(select(Subscription).where(Subscription.user_id == notes["user_id"]))

    now = utcnow()
    if sub is not None:
        if event_type in ("payment.captured", "subscription.charged", "subscription.activated"):
            amount = int(payment_entity.get("amount") or MONTHLY_PRICE_PAISE)
            if amount < MONTHLY_PRICE_PAISE:
                sub.status = "payment_failed"
                db.add(
                    PaymentTransaction(
                        subscription_id=sub.id,
                        user_id=sub.user_id,
                        provider="razorpay",
                        provider_payment_id=provider_payment_id,
                        provider_order_id=provider_order_id,
                        provider_subscription_id=provider_sub_id,
                        amount_paise=amount,
                        currency=str(payment_entity.get("currency") or "INR"),
                        status="failed",
                        failure_reason="Underpaid amount",
                    )
                )
            else:
                base_start = (
                    sub.current_billing_period_end
                    if sub.current_billing_period_end and sub.current_billing_period_end > now
                    else now
                )
                period_end = base_start + timedelta(days=MONTHLY_PERIOD_DAYS)
                sub.status = "active"
                sub.subscription_start_date = sub.subscription_start_date or now
                sub.current_billing_period_start = now
                sub.current_billing_period_end = period_end
                sub.last_successful_payment_at = now
                sub.next_billing_date = period_end
                sub.cancellation_date = None
                db.add(
                    PaymentTransaction(
                        subscription_id=sub.id,
                        user_id=sub.user_id,
                        provider="razorpay",
                        provider_payment_id=provider_payment_id,
                        provider_order_id=provider_order_id,
                        provider_subscription_id=provider_sub_id,
                        amount_paise=amount,
                        currency=str(payment_entity.get("currency") or "INR"),
                        status="captured",
                        payment_method=payment_entity.get("method"),
                        paid_at=now,
                    )
                )
        elif event_type in ("payment.failed", "subscription.halted"):
            sub.status = "payment_failed"
            db.add(
                PaymentTransaction(
                    subscription_id=sub.id,
                    user_id=sub.user_id,
                    provider="razorpay",
                    provider_payment_id=provider_payment_id,
                    provider_order_id=provider_order_id,
                    provider_subscription_id=provider_sub_id,
                    amount_paise=int(payment_entity.get("amount") or MONTHLY_PRICE_PAISE),
                    currency=str(payment_entity.get("currency") or "INR"),
                    status="failed",
                    failure_reason=payment_entity.get("error_description") or "Payment failed at gateway",
                    payment_method=payment_entity.get("method"),
                )
            )
        elif event_type == "subscription.pending":
            sub.status = "past_due"
        elif event_type == "subscription.cancelled":
            sub.status = "cancelled"
            sub.cancellation_date = now
            sub.next_billing_date = None

    await db.commit()
    return {"status": "ok", "duplicate": False, "event_id": resolved_event_id, "event_type": event_type}


async def list_billing_history(db: AsyncSession, user: User) -> list[PaymentTransaction]:
    result = await db.execute(
        select(PaymentTransaction)
        .where(PaymentTransaction.user_id == user.id)
        .order_by(PaymentTransaction.created_at.desc())
    )
    return list(result.scalars().all())
