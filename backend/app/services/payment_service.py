"""Payment provider abstraction and Razorpay integration (INR ₹29/month + 3-day trial)."""

import hashlib
import hmac
import uuid
from dataclasses import dataclass
from typing import Protocol

import httpx

from app.core.config import get_settings
from app.core.logging import get_logger

logger = get_logger(__name__)


@dataclass
class CheckoutOrderResult:
    provider: str
    order_id: str | None
    subscription_id: str | None
    amount_paise: int
    currency: str
    key_id: str
    mode: str  # "razorpay_subscription" | "razorpay_order" | "manual_checkout" | "mock_dev"
    supports_mandate: bool


class PaymentProvider(Protocol):
    async def create_checkout_order(
        self,
        *,
        user_id: str,
        user_email: str,
        amount_paise: int,
        currency: str,
        payment_method: str,
        mandate_consent: bool,
    ) -> CheckoutOrderResult: ...

    async def cancel_remote_subscription(self, provider_subscription_id: str) -> None: ...

    def verify_checkout_signature(
        self,
        *,
        payment_id: str,
        order_id: str | None,
        subscription_id: str | None,
        signature: str,
    ) -> bool: ...

    def verify_webhook_signature(self, raw_body: bytes, signature: str) -> bool: ...


class RazorpayPaymentProvider:
    """Razorpay India payment gateway supporting UPI, Cards, Orders, Subscriptions & Webhooks."""

    API_BASE = "https://api.razorpay.com/v1"

    def __init__(self) -> None:
        self.settings = get_settings()

    @property
    def is_configured(self) -> bool:
        return bool(self.settings.razorpay_key_id and self.settings.razorpay_key_secret)

    async def create_checkout_order(
        self,
        *,
        user_id: str,
        user_email: str,
        amount_paise: int,
        currency: str,
        payment_method: str,
        mandate_consent: bool,
    ) -> CheckoutOrderResult:
        if not self.is_configured:
            if self.settings.payment_provider == "mock_dev" and self.settings.environment != "production":
                order_id = f"order_dev_{uuid.uuid4().hex[:14]}"
                return CheckoutOrderResult(
                    provider="razorpay",
                    order_id=order_id,
                    subscription_id=None,
                    amount_paise=amount_paise,
                    currency=currency,
                    key_id="rzp_test_dev_placeholder",
                    mode="mock_dev",
                    supports_mandate=False,
                )
            raise RuntimeError(
                "Razorpay credentials are not configured. Set RAZORPAY_KEY_ID and RAZORPAY_KEY_SECRET."
            )

        auth = (self.settings.razorpay_key_id, self.settings.razorpay_key_secret)
        async with httpx.AsyncClient(timeout=20.0) as client:
            if mandate_consent and self.settings.razorpay_plan_id:
                resp = await client.post(
                    f"{self.API_BASE}/subscriptions",
                    auth=auth,
                    json={
                        "plan_id": self.settings.razorpay_plan_id,
                        "total_count": 120,
                        "customer_notify": 1,
                        "notes": {
                            "user_id": user_id,
                            "payment_method_preference": payment_method,
                        },
                    },
                )
                resp.raise_for_status()
                payload = resp.json()
                return CheckoutOrderResult(
                    provider="razorpay",
                    order_id=None,
                    subscription_id=payload["id"],
                    amount_paise=amount_paise,
                    currency=currency,
                    key_id=self.settings.razorpay_key_id,
                    mode="razorpay_subscription",
                    supports_mandate=True,
                )

            resp = await client.post(
                f"{self.API_BASE}/orders",
                auth=auth,
                json={
                    "amount": amount_paise,
                    "currency": currency,
                    "receipt": f"rdx_{uuid.uuid4().hex[:16]}",
                    "notes": {
                        "user_id": user_id,
                        "email": user_email,
                        "payment_method": payment_method,
                    },
                },
            )
            resp.raise_for_status()
            payload = resp.json()
            return CheckoutOrderResult(
                provider="razorpay",
                order_id=payload["id"],
                subscription_id=None,
                amount_paise=amount_paise,
                currency=currency,
                key_id=self.settings.razorpay_key_id,
                mode="razorpay_order",
                supports_mandate=False,
            )

    async def cancel_remote_subscription(self, provider_subscription_id: str) -> None:
        if not self.is_configured or not provider_subscription_id:
            return
        if provider_subscription_id.startswith("sub_dev_"):
            return
        auth = (self.settings.razorpay_key_id, self.settings.razorpay_key_secret)
        async with httpx.AsyncClient(timeout=20.0) as client:
            resp = await client.post(
                f"{self.API_BASE}/subscriptions/{provider_subscription_id}/cancel",
                auth=auth,
                json={"cancel_at_cycle_end": 0},
            )
            if resp.status_code not in (200, 204):
                logger.warning(
                    "Razorpay remote cancellation returned non-200",
                    extra={"extra_data": {"status_code": resp.status_code}},
                )

    def verify_checkout_signature(
        self,
        *,
        payment_id: str,
        order_id: str | None,
        subscription_id: str | None,
        signature: str,
    ) -> bool:
        secret = self.settings.razorpay_key_secret
        if not secret and self.settings.payment_provider == "mock_dev" and self.settings.environment != "production":
            secret = "dev-razorpay-secret"
        if not secret:
            return False

        if order_id:
            message = f"{order_id}|{payment_id}"
        elif subscription_id:
            message = f"{payment_id}|{subscription_id}"
        else:
            return False

        expected = hmac.new(
            secret.encode("utf-8"),
            message.encode("utf-8"),
            hashlib.sha256,
        ).hexdigest()
        return hmac.compare_digest(expected, signature)

    def verify_webhook_signature(self, raw_body: bytes, signature: str) -> bool:
        secret = self.settings.razorpay_webhook_secret
        if not secret and self.settings.payment_provider == "mock_dev" and self.settings.environment != "production":
            secret = "dev-razorpay-webhook-secret"
        if not secret or not signature:
            return False

        expected = hmac.new(
            secret.encode("utf-8"),
            raw_body,
            hashlib.sha256,
        ).hexdigest()
        return hmac.compare_digest(expected, signature)


def get_payment_provider() -> PaymentProvider:
    return RazorpayPaymentProvider()


def sign_razorpay_payload(message: str, secret: str) -> str:
    """Helper for tests and signature generation."""
    return hmac.new(secret.encode("utf-8"), message.encode("utf-8"), hashlib.sha256).hexdigest()
