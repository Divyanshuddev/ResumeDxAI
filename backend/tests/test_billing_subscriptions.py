"""Comprehensive subscription, 3-day free trial, ₹29/month payment, webhook, and access control tests."""

import json
from datetime import UTC, datetime, timedelta

import pytest
from httpx import AsyncClient
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import Subscription
from app.services.payment_service import sign_razorpay_payload
from tests.conftest import activate_trial, register_and_login


@pytest.mark.asyncio
async def test_default_registration_starts_no_payment_3_day_trial_and_requires_subscription_after_expiry(
    client: AsyncClient, db_session: AsyncSession
):
    user, token = await register_and_login(client, email="autotrial@example.com")
    headers = {"Authorization": f"Bearer {token}"}

    sub_resp = await client.get("/api/v1/billing/subscription", headers=headers)
    assert sub_resp.status_code == 200
    sub_data = sub_resp.json()
    assert sub_data["status"] == "trialing"
    assert sub_data["has_premium_access"] is True
    assert sub_data["mandate_consent_given"] is False
    assert sub_data["next_billing_date"] is None

    resume = (
        await client.post("/api/v1/resumes", headers=headers, json={"title": "Trial Resume"})
    ).json()
    chat_ok = await client.post(
        f"/api/v1/resumes/{resume['id']}/chat",
        headers=headers,
        json={"message": "Change to two-column layout"},
    )
    assert chat_ok.status_code == 200

    # Simulate 3 days passing
    sub = await db_session.scalar(select(Subscription).where(Subscription.user_id == user["id"]))
    assert sub is not None
    sub.trial_end_date = datetime.now(UTC) - timedelta(minutes=1)
    await db_session.commit()

    # Now user must subscribe (₹29/mo); resumes remain intact
    blocked = await client.post(
        f"/api/v1/resumes/{resume['id']}/chat",
        headers=headers,
        json={"message": "Increase name size"},
    )
    assert blocked.status_code == 402
    assert blocked.json()["detail"]["code"] == "SUBSCRIPTION_REQUIRED"


@pytest.mark.asyncio
async def test_trial_activation_requires_explicit_consent_and_grants_3_days(client: AsyncClient):
    _, token = await register_and_login(
        client, email="trial@example.com", start_free_trial=False
    )
    headers = {"Authorization": f"Bearer {token}"}

    # Without consent -> 400
    no_consent = await client.post(
        "/api/v1/billing/trial/activate",
        headers=headers,
        json={"consent_to_terms_and_renewal": False, "preferred_payment_method": "manual_after_trial"},
    )
    assert no_consent.status_code == 400

    # With consent -> activates 3-day ₹0 trial
    sub = await activate_trial(client, token)
    assert sub["status"] == "trialing"
    assert sub["trial_days"] == 3
    assert sub["monthly_price_inr"] == 29
    assert sub["monthly_price_paise"] == 2900
    assert sub["has_premium_access"] is True
    assert sub["trial_remaining_seconds"] > 2 * 86400

    # Duplicate trial attempt rejected
    second = await client.post(
        "/api/v1/billing/trial/activate",
        headers=headers,
        json={"consent_to_terms_and_renewal": True, "preferred_payment_method": "manual_after_trial"},
    )
    assert second.status_code == 409


@pytest.mark.asyncio
async def test_unauthorized_premium_access_and_trial_expiration_preserves_resumes(
    client: AsyncClient, db_session: AsyncSession
):
    # Unauthenticated request rejected -> 401
    assert (await client.get("/api/v1/billing/subscription")).status_code == 401

    user, token = await register_and_login(
        client, email="expire@example.com", start_free_trial=False
    )
    headers = {"Authorization": f"Bearer {token}"}

    # Create resume before trial -> allowed
    resume = (
        await client.post("/api/v1/resumes", headers=headers, json={"title": "Preserved Resume"})
    ).json()
    resume_id = resume["id"]

    # Without trial/subscription, premium AI chat and PDF export are blocked -> 402
    blocked_chat = await client.post(
        f"/api/v1/resumes/{resume_id}/chat",
        headers=headers,
        json={"message": "Make my resume two-column"},
    )
    assert blocked_chat.status_code == 402
    assert blocked_chat.json()["detail"]["code"] == "TRIAL_AVAILABLE"

    blocked_pdf = await client.post(f"/api/v1/resumes/{resume_id}/export/pdf", headers=headers)
    assert blocked_pdf.status_code == 402

    # Activate trial -> AI chat succeeds
    await activate_trial(client, token)
    allowed_chat = await client.post(
        f"/api/v1/resumes/{resume_id}/chat",
        headers=headers,
        json={"message": "Increase my name font size"},
    )
    assert allowed_chat.status_code == 200

    # Expire the trial in PostgreSQL
    sub = await db_session.scalar(select(Subscription).where(Subscription.user_id == user["id"]))
    assert sub is not None
    sub.trial_end_date = datetime.now(UTC) - timedelta(hours=1)
    await db_session.commit()

    # After expiration -> status transitions to expired, premium blocked, saved resume preserved!
    sub_resp = await client.get("/api/v1/billing/subscription", headers=headers)
    assert sub_resp.status_code == 200
    assert sub_resp.json()["status"] == "expired"
    assert sub_resp.json()["has_premium_access"] is False

    blocked_after_expiry = await client.post(
        f"/api/v1/resumes/{resume_id}/chat",
        headers=headers,
        json={"message": "Change to corporate template"},
    )
    assert blocked_after_expiry.status_code == 402

    # Saved resume is still intact & accessible!
    preserved = await client.get(f"/api/v1/resumes/{resume_id}", headers=headers)
    assert preserved.status_code == 200
    assert preserved.json()["title"] == "Preserved Resume"


@pytest.mark.asyncio
async def test_successful_and_failed_payment_verification(client: AsyncClient):
    _, token = await register_and_login(client, email="pay@example.com")
    headers = {"Authorization": f"Bearer {token}"}

    checkout = await client.post(
        "/api/v1/billing/checkout",
        headers=headers,
        json={"payment_method": "upi", "mandate_consent": True},
    )
    assert checkout.status_code == 200
    order_id = checkout.json()["checkout"]["order_id"]
    assert checkout.json()["checkout"]["amount_paise"] == 2900

    # Forged signature fails and marks payment_failed
    bad_verify = await client.post(
        "/api/v1/billing/verify",
        headers=headers,
        json={
            "razorpay_payment_id": "pay_bad_001",
            "razorpay_order_id": order_id,
            "razorpay_signature": "forged_signature_value",
            "payment_method": "upi",
        },
    )
    assert bad_verify.status_code == 400

    sub_after_fail = (await client.get("/api/v1/billing/subscription", headers=headers)).json()
    assert sub_after_fail["status"] == "payment_failed"
    assert sub_after_fail["has_premium_access"] is False

    # Retry checkout and verify valid Razorpay HMAC signature
    retry = await client.post(
        "/api/v1/billing/retry",
        headers=headers,
        json={"payment_method": "upi", "mandate_consent": True},
    )
    assert retry.status_code == 200
    retry_order_id = retry.json()["checkout"]["order_id"]
    payment_id = "pay_valid_29inr"
    valid_sig = sign_razorpay_payload(f"{retry_order_id}|{payment_id}", "test-razorpay-key-secret")

    ok_verify = await client.post(
        "/api/v1/billing/verify",
        headers=headers,
        json={
            "razorpay_payment_id": payment_id,
            "razorpay_order_id": retry_order_id,
            "razorpay_signature": valid_sig,
            "payment_method": "upi",
        },
    )
    assert ok_verify.status_code == 200
    sub_active = ok_verify.json()
    assert sub_active["status"] == "active"
    assert sub_active["has_premium_access"] is True
    assert sub_active["monthly_price_inr"] == 29

    history = (await client.get("/api/v1/billing/history", headers=headers)).json()
    assert len(history) >= 2
    assert any(tx["status"] == "captured" and tx["amount_paise"] == 2900 for tx in history)


@pytest.mark.asyncio
async def test_monthly_renewal_cancellation_and_duplicate_webhooks(
    client: AsyncClient, db_session: AsyncSession
):
    user, token = await register_and_login(client, email="webhook@example.com")
    headers = {"Authorization": f"Bearer {token}"}

    # Initial checkout creates subscription record
    checkout = (
        await client.post(
            "/api/v1/billing/checkout",
            headers=headers,
            json={"payment_method": "card", "mandate_consent": True},
        )
    ).json()
    order_id = checkout["checkout"]["order_id"]

    # Webhook: payment.captured activates subscription
    payload_1 = {
        "event": "payment.captured",
        "payload": {
            "payment": {
                "entity": {
                    "id": "pay_wh_001",
                    "order_id": order_id,
                    "amount": 2900,
                    "currency": "INR",
                    "method": "upi",
                    "notes": {"user_id": user["id"]},
                }
            }
        },
    }
    raw_1 = json.dumps(payload_1).encode("utf-8")
    sig_1 = sign_razorpay_payload(raw_1.decode("utf-8"), "test-razorpay-webhook-secret")

    wh_1 = await client.post(
        "/api/v1/billing/webhooks/razorpay",
        content=raw_1,
        headers={
            "Content-Type": "application/json",
            "X-Razorpay-Signature": sig_1,
            "X-Razorpay-Event-Id": "evt_capture_001",
        },
    )
    assert wh_1.status_code == 200
    assert wh_1.json()["duplicate"] is False

    sub_after_wh1 = (await client.get("/api/v1/billing/subscription", headers=headers)).json()
    assert sub_after_wh1["status"] == "active"
    first_period_end = sub_after_wh1["current_billing_period_end"]

    # Duplicate webhook with same event_id -> idempotent (no double charge/extension)
    wh_dup = await client.post(
        "/api/v1/billing/webhooks/razorpay",
        content=raw_1,
        headers={
            "Content-Type": "application/json",
            "X-Razorpay-Signature": sig_1,
            "X-Razorpay-Event-Id": "evt_capture_001",
        },
    )
    assert wh_dup.status_code == 200
    assert wh_dup.json()["duplicate"] is True
    sub_after_dup = (await client.get("/api/v1/billing/subscription", headers=headers)).json()
    assert sub_after_dup["current_billing_period_end"] == first_period_end

    # Monthly renewal webhook extends billing period by another 30 days
    payload_renew = {
        "event": "subscription.charged",
        "payload": {
            "payment": {
                "entity": {
                    "id": "pay_wh_002",
                    "amount": 2900,
                    "currency": "INR",
                    "method": "upi",
                    "notes": {"user_id": user["id"]},
                }
            }
        },
    }
    raw_renew = json.dumps(payload_renew).encode("utf-8")
    sig_renew = sign_razorpay_payload(raw_renew.decode("utf-8"), "test-razorpay-webhook-secret")
    wh_renew = await client.post(
        "/api/v1/billing/webhooks/razorpay",
        content=raw_renew,
        headers={
            "Content-Type": "application/json",
            "X-Razorpay-Signature": sig_renew,
            "X-Razorpay-Event-Id": "evt_renew_002",
        },
    )
    assert wh_renew.status_code == 200
    sub_renewed = (await client.get("/api/v1/billing/subscription", headers=headers)).json()
    assert sub_renewed["current_billing_period_end"] > first_period_end

    # Invalid webhook signature rejected -> 401
    bad_wh = await client.post(
        "/api/v1/billing/webhooks/razorpay",
        content=raw_renew,
        headers={
            "Content-Type": "application/json",
            "X-Razorpay-Signature": "wrong",
            "X-Razorpay-Event-Id": "evt_bad",
        },
    )
    assert bad_wh.status_code == 401

    # User cancellation stops future billing
    cancel_resp = await client.post("/api/v1/billing/cancel", headers=headers)
    assert cancel_resp.status_code == 200
    cancelled = cancel_resp.json()
    assert cancelled["status"] == "cancelled"
    assert cancelled["cancellation_date"] is not None
    assert cancelled["next_billing_date"] is None
    assert cancelled["has_premium_access"] is False
