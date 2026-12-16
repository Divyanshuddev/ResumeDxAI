"use client";

import React, { useEffect, useState } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import {
  AlertTriangle,
  ArrowLeft,
  CheckCircle2,
  Clock,
  CreditCard,
  Loader2,
  RefreshCw,
  ShieldCheck,
  XCircle,
} from "lucide-react";
import { BrandLogo } from "@/components/common/Logo";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { formatDateTime, formatRemainingTime } from "@/lib/utils";
import { billingApi } from "@/services/api";
import type { PaymentTransactionOut, SubscriptionOut } from "@/types/resume";

export default function BillingPage() {
  const router = useRouter();
  const [sub, setSub] = useState<SubscriptionOut | null>(null);
  const [history, setHistory] = useState<PaymentTransactionOut[]>([]);
  const [loading, setLoading] = useState(true);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [notice, setNotice] = useState<string | null>(null);

  // Optional toggle to show payment checkout early while still in 3-day free trial
  const [showEarlySubscribe, setShowEarlySubscribe] = useState(false);

  // Payment method + manual verification confirmation for dev/Razorpay
  const [payMethod, setPayMethod] = useState<"upi" | "card">("upi");
  const [mandateConsent, setMandateConsent] = useState(true);
  const [pendingCheckout, setPendingCheckout] = useState<{
    mode: string;
    key_id: string;
    order_id: string | null;
    subscription_id: string | null;
    amount_paise: number;
  } | null>(null);
  const [paymentIdInput, setPaymentIdInput] = useState("");
  const [signatureInput, setSignatureInput] = useState("");

  const refreshBilling = async () => {
    const [subscription, txs] = await Promise.all([billingApi.status(), billingApi.history()]);
    setSub(subscription);
    setHistory(txs);
  };

  useEffect(() => {
    refreshBilling()
      .then(() => setLoading(false))
      .catch(() => {
        router.replace("/login");
      });
  }, [router]);

  const handleActivateTrial = async () => {
    setBusy(true);
    setError(null);
    setNotice(null);
    try {
      await billingApi.activateTrial({
        consent_to_terms_and_renewal: true,
        preferred_payment_method: "manual_after_trial",
      });
      await refreshBilling();
      setNotice("Your 3-day free trial (₹0, no payment required) is now active!");
    } catch (err) {
      setError(err instanceof Error ? err.message : "Could not activate trial.");
    } finally {
      setBusy(false);
    }
  };

  const handleStartCheckout = async (isRetry = false) => {
    setBusy(true);
    setError(null);
    setNotice(null);
    try {
      const fn = isRetry ? billingApi.retryCheckout : billingApi.createCheckout;
      const res = await fn({
        payment_method: payMethod,
        mandate_consent: mandateConsent,
      });
      setSub(res.subscription);
      setPendingCheckout(res.checkout);
      await refreshBilling();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Checkout creation failed.");
    } finally {
      setBusy(false);
    }
  };

  const handleVerifyPayment = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!pendingCheckout) return;
    setBusy(true);
    setError(null);
    try {
      await billingApi.verifyPayment({
        razorpay_payment_id: paymentIdInput.trim(),
        razorpay_order_id: pendingCheckout.order_id,
        razorpay_subscription_id: pendingCheckout.subscription_id,
        razorpay_signature: signatureInput.trim(),
        payment_method: payMethod,
      });
      setPendingCheckout(null);
      setPaymentIdInput("");
      setSignatureInput("");
      await refreshBilling();
      setNotice("Payment verified! Your ₹29/month ResumeDxAI Pro subscription is active.");
    } catch (err) {
      setError(err instanceof Error ? err.message : "Payment verification failed.");
      await refreshBilling();
    } finally {
      setBusy(false);
    }
  };

  const handleCancel = async () => {
    setBusy(true);
    setError(null);
    setNotice(null);
    try {
      await billingApi.cancel();
      await refreshBilling();
      setNotice(
        "Subscription cancelled. Future billing has stopped and all your saved resumes remain preserved."
      );
    } catch (err) {
      setError(err instanceof Error ? err.message : "Cancellation failed.");
    } finally {
      setBusy(false);
    }
  };

  if (loading || !sub) {
    return (
      <div className="bg-tech-grid flex min-h-screen items-center justify-center bg-background">
        <Loader2 className="h-7 w-7 animate-spin text-orange-500" />
      </div>
    );
  }

  return (
    <div className="bg-tech-grid min-h-screen bg-background">
      <header className="border-b border-border bg-card/90 backdrop-blur-md">
        <div className="mx-auto flex h-16 max-w-5xl items-center justify-between px-4 sm:px-6">
          <BrandLogo href="/dashboard" />
          <Link
            href="/dashboard"
            className="inline-flex items-center gap-1.5 rounded-lg border border-border bg-background px-3 py-1.5 font-mono text-xs hover:border-orange-500/50"
          >
            <ArrowLeft className="h-3.5 w-3.5" />
            Back to Dashboard
          </Link>
        </div>
      </header>

      <main className="mx-auto max-w-5xl space-y-6 px-4 py-8 sm:px-6">
        <div>
          <h1 className="text-2xl font-bold">Subscription &amp; Billing</h1>
          <p className="mt-1 font-mono text-xs text-muted-foreground">
            3 Days Free (₹0) – Then ₹29/Month (INR). Saved resumes are never deleted on expiry.
          </p>
        </div>

        {notice && (
          <div className="flex items-center gap-2 rounded-xl border border-emerald-500/40 bg-emerald-500/10 p-4 text-xs text-emerald-400">
            <CheckCircle2 className="h-4 w-4 shrink-0" />
            <span>{notice}</span>
          </div>
        )}

        {error && (
          <div className="flex items-center gap-2 rounded-xl border border-destructive/40 bg-destructive/10 p-4 text-xs text-destructive">
            <AlertTriangle className="h-4 w-4 shrink-0" />
            <span>{error}</span>
          </div>
        )}

        {/* Current Plan Summary */}
        <section className="rounded-2xl border border-border bg-card p-6">
          <div className="flex flex-wrap items-start justify-between gap-4 border-b border-border pb-4">
            <div>
              <div className="font-mono text-xs uppercase tracking-wider text-orange-500">
                Current Plan
              </div>
              <h2 className="mt-1 text-xl font-bold">{sub.plan_name}</h2>
              <p className="mt-1 text-xs text-muted-foreground">{sub.disclosure_text}</p>
            </div>
            <span className="rounded-full border border-orange-500/40 bg-orange-500/15 px-3 py-1 font-mono text-xs font-bold uppercase text-orange-500">
              {sub.status.replace("_", " ")}
            </span>
          </div>

          <div className="mt-5 grid gap-4 text-xs sm:grid-cols-2 lg:grid-cols-4">
            <div className="rounded-xl border border-border bg-background/60 p-3.5">
              <div className="font-mono text-[10px] uppercase text-muted-foreground">
                Monthly Price
              </div>
              <div className="mt-1 text-lg font-bold text-foreground">
                ₹{sub.monthly_price_inr}/month
              </div>
              <div className="font-mono text-[10px] text-muted-foreground">Currency: INR</div>
            </div>

            <div className="rounded-xl border border-border bg-background/60 p-3.5">
              <div className="font-mono text-[10px] uppercase text-muted-foreground">
                Trial Remaining
              </div>
              <div className="mt-1 flex items-center gap-1.5 text-base font-bold text-foreground">
                <Clock className="h-4 w-4 text-orange-500" />
                {sub.status === "trialing"
                  ? formatRemainingTime(sub.trial_remaining_seconds)
                  : sub.trial_start_date
                    ? "Completed"
                    : "3 days available"}
              </div>
              <div className="font-mono text-[10px] text-muted-foreground">
                Ends: {formatDateTime(sub.trial_end_date)}
              </div>
            </div>

            <div className="rounded-xl border border-border bg-background/60 p-3.5">
              <div className="font-mono text-[10px] uppercase text-muted-foreground">
                Next Billing Date
              </div>
              <div className="mt-1 text-sm font-bold text-foreground">
                {formatDateTime(sub.next_billing_date)}
              </div>
              <div className="font-mono text-[10px] text-muted-foreground">
                {sub.requires_manual_checkout_on_expiry
                  ? "Manual renewal required"
                  : "Autopay mandate"}
              </div>
            </div>

            <div className="rounded-xl border border-border bg-background/60 p-3.5">
              <div className="font-mono text-[10px] uppercase text-muted-foreground">
                Premium Features
              </div>
              <div className="mt-1 text-sm font-bold text-foreground">
                {sub.has_premium_access ? "Unlocked" : "Paused"}
              </div>
              <div className="font-mono text-[10px] text-muted-foreground">
                {sub.cancellation_date
                  ? `Cancelled ${formatDateTime(sub.cancellation_date)}`
                  : "Resumes always preserved"}
              </div>
            </div>
          </div>
        </section>

        {/* Free Trial Activation (if unused — NO payment required) */}
        {sub.trial_start_date === null && (
          <section className="orange-glow-border rounded-2xl border border-orange-500/40 bg-card p-6">
            <h3 className="text-lg font-bold">Start Your 3-Day Free Trial (₹0 · No Payment Required)</h3>
            <p className="mt-1 text-xs text-muted-foreground">
              Enjoy full AI conversational editing, 5 templates, job matching, and A4 PDF export
              for 3 days without entering any card or UPI details. Only after your 3 days end will
              you need to subscribe for ₹29/month (INR) to continue.
            </p>
            <div className="mt-4">
              <Button
                type="button"
                disabled={busy}
                onClick={() => void handleActivateTrial()}
                className="font-mono"
              >
                {busy && <Loader2 className="h-4 w-4 animate-spin" />}
                Start 3-Day Free Trial (No Payment Needed)
              </Button>
            </div>
          </section>
        )}

        {/* Active Free Trial Notice (No payment required until 3 days end) */}
        {sub.status === "trialing" && !showEarlySubscribe && (
          <section className="rounded-2xl border border-emerald-500/30 bg-card p-6">
            <div className="flex flex-wrap items-center justify-between gap-4">
              <div>
                <h3 className="text-base font-bold text-emerald-400">
                  3-Day Free Trial Active — No Payment Required
                </h3>
                <p className="mt-1 text-xs text-muted-foreground">
                  You have full access until {formatDateTime(sub.trial_end_date)}. No automatic
                  charge will be made. Once your 3 days are over, subscribe for ₹29/month to keep
                  using AI editing and PDF export.
                </p>
              </div>
              <Button
                type="button"
                variant="outline"
                size="sm"
                onClick={() => setShowEarlySubscribe(true)}
                className="font-mono text-xs"
              >
                Subscribe Early (₹29/mo)
              </Button>
            </div>
          </section>
        )}

        {/* Subscribe / Retry ₹29/Month Checkout (shown automatically after 3-day trial ends or if clicked early) */}
        {sub.status !== "active" &&
          sub.trial_start_date !== null &&
          (sub.status !== "trialing" || showEarlySubscribe) && (
          <section className="rounded-2xl border border-border bg-card p-6">
            <div className="flex flex-wrap items-center justify-between gap-4">
              <div>
                <h3 className="text-lg font-bold">
                  {sub.status === "payment_failed"
                    ? "Retry ₹29/Month Subscription Payment"
                    : sub.status === "expired"
                      ? "Your 3-Day Free Trial Has Ended — Subscribe for ₹29/Month"
                      : "Subscribe to ResumeDxAI Pro — ₹29/Month"}
                </h3>
                <p className="mt-1 text-xs text-muted-foreground">
                  Pay ₹29 INR via Razorpay (UPI or Card). Card numbers, CVVs, and UPI PINs are
                  never stored by ResumeDxAI.
                </p>
              </div>
              <div className="flex items-center gap-2 font-mono text-xs">
                <ShieldCheck className="h-4 w-4 text-emerald-500" />
                Verified via Razorpay HMAC
              </div>
            </div>

            <div className="mt-4 flex flex-wrap items-center gap-3">
              <select
                aria-label="Payment method"
                value={payMethod}
                onChange={(e) => setPayMethod(e.target.value as "upi" | "card")}
                className="h-10 rounded-lg border border-input bg-background px-3 text-xs"
              >
                <option value="upi">UPI (GPay / PhonePe / Paytm / BHIM)</option>
                <option value="card">Debit / Credit Card</option>
              </select>

              <label className="flex items-center gap-2 text-xs text-muted-foreground">
                <input
                  type="checkbox"
                  checked={mandateConsent}
                  onChange={(e) => setMandateConsent(e.target.checked)}
                  className="accent-orange-500"
                />
                Authorize ₹29/month recurring renewal where supported
              </label>

              <Button
                type="button"
                disabled={busy}
                onClick={() => void handleStartCheckout(sub.status === "payment_failed")}
                className="font-mono text-xs"
              >
                {sub.status === "payment_failed" ? (
                  <RefreshCw className="h-3.5 w-3.5" />
                ) : (
                  <CreditCard className="h-3.5 w-3.5" />
                )}
                Proceed to ₹29 Checkout
              </Button>
            </div>

            {pendingCheckout && (
              <form
                onSubmit={handleVerifyPayment}
                className="mt-5 space-y-3 rounded-xl border border-orange-500/40 bg-background/70 p-4 text-xs"
              >
                <div className="font-mono font-bold text-orange-500">
                  Checkout Session Created ({pendingCheckout.mode}) — Amount: ₹
                  {(pendingCheckout.amount_paise / 100).toFixed(0)} INR
                </div>
                <p className="text-muted-foreground">
                  Order ID: <code className="text-foreground">{pendingCheckout.order_id || pendingCheckout.subscription_id}</code>.
                  Complete Razorpay checkout and submit the verified Razorpay payment ID and HMAC
                  signature for server-side verification.
                </p>
                <div className="grid gap-3 sm:grid-cols-2">
                  <Input
                    required
                    value={paymentIdInput}
                    onChange={(e) => setPaymentIdInput(e.target.value)}
                    placeholder="Razorpay Payment ID (e.g., pay_...)"
                  />
                  <Input
                    required
                    value={signatureInput}
                    onChange={(e) => setSignatureInput(e.target.value)}
                    placeholder="Razorpay Signature (HMAC-SHA256)"
                  />
                </div>
                <Button type="submit" size="sm" disabled={busy}>
                  Verify Payment &amp; Activate
                </Button>
              </form>
            )}
          </section>
        )}

        {/* Cancel Subscription */}
        {(sub.status === "active" || sub.status === "trialing") && (
          <section className="flex flex-col justify-between gap-4 rounded-2xl border border-border bg-card p-6 sm:flex-row sm:items-center">
            <div>
              <h3 className="text-sm font-bold">Cancel Subscription</h3>
              <p className="mt-1 text-xs text-muted-foreground">
                Stop future renewals immediately. Your saved resumes are never deleted when you cancel.
              </p>
            </div>
            <Button
              type="button"
              variant="outline"
              disabled={busy}
              onClick={() => void handleCancel()}
              className="border-destructive/40 text-destructive hover:bg-destructive/10"
            >
              <XCircle className="h-4 w-4" />
              Cancel Subscription
            </Button>
          </section>
        )}

        {/* Payment History */}
        <section className="rounded-2xl border border-border bg-card p-6">
          <h3 className="text-base font-bold">Payment History</h3>
          {history.length === 0 ? (
            <p className="mt-2 text-xs text-muted-foreground">
              No payment transactions recorded yet.
            </p>
          ) : (
            <div className="mt-4 overflow-x-auto">
              <table className="w-full text-left text-xs">
                <thead className="border-b border-border font-mono text-[10px] uppercase text-muted-foreground">
                  <tr>
                    <th className="py-2 pr-4">Date</th>
                    <th className="py-2 pr-4">Amount</th>
                    <th className="py-2 pr-4">Method</th>
                    <th className="py-2 pr-4">Status</th>
                    <th className="py-2">Reference</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-border/60">
                  {history.map((tx) => (
                    <tr key={tx.id}>
                      <td className="py-2.5 pr-4 font-mono">{formatDateTime(tx.created_at)}</td>
                      <td className="py-2.5 pr-4 font-semibold">
                        ₹{(tx.amount_paise / 100).toFixed(0)} {tx.currency}
                      </td>
                      <td className="py-2.5 pr-4 uppercase">{tx.payment_method || "—"}</td>
                      <td className="py-2.5 pr-4 font-mono">{tx.status}</td>
                      <td className="py-2.5 font-mono text-[11px] text-muted-foreground">
                        {tx.provider_payment_id || tx.provider_order_id || "—"}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </section>
      </main>
    </div>
  );
}
