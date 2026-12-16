import Link from "next/link";
import {
  ArrowRight,
  Check,
  Crown,
  Headphones,
  Layers,
  ShieldCheck,
  Zap,
} from "lucide-react";
import { Navbar } from "@/components/common/Navbar";

const FEATURES = [
  "3-day free trial at ₹0 — full premium access",
  "Conversational AI Resume Architect & live updates",
  "All 5 ATS-ready templates (1-col & 2-col)",
  "Upload & parse existing PDF / DOCX resumes",
  "Job description matching & ATS compatibility report",
  "Unlimited undo, redo & version history checkpoints",
  "Selectable-text A4 multi-page PDF export",
  "Cancel anytime — saved resumes are always preserved",
];

const FAQS = [
  {
    q: "Will I be charged during the 3-day free trial?",
    a: "Never. Your 3-day free trial costs ₹0. We clearly show whether recurring UPI/card mandate autopay is enabled or if you will complete manual checkout when the trial expires.",
  },
  {
    q: "What happens after the 3-day free trial ends?",
    a: "Continuing ResumeDxAI Pro costs ₹29/month (INR). If your trial expires without renewal, AI editing and PDF export pause while all of your saved resumes remain intact and accessible.",
  },
  {
    q: "What payment methods are supported in India?",
    a: "Payments run through Razorpay supporting UPI, Debit/Credit Cards, and recurring mandates where supported. ResumeDxAI never stores card numbers, CVVs, or UPI PINs.",
  },
  {
    q: "How do I cancel my subscription?",
    a: "Visit Dashboard → Billing anytime and click Cancel Subscription. Future billing stops immediately and your saved resumes stay safely preserved in your account.",
  },
];

export default function PricingPage() {
  return (
    <div className="bg-tech-grid relative min-h-screen overflow-hidden bg-background">
      <div
        aria-hidden="true"
        className="pointer-events-none fixed -left-40 -top-40 h-96 w-96 rounded-full bg-orange-500/15 blur-3xl"
      />
      <div
        aria-hidden="true"
        className="pointer-events-none fixed -bottom-40 -right-40 h-96 w-96 rounded-full bg-orange-500/10 blur-3xl"
      />

      <Navbar />

      <main className="relative mx-auto max-w-5xl px-4 pb-20 pt-12 sm:px-6">
        <div className="text-center">
          <div className="inline-flex items-center gap-1.5 rounded-full border border-orange-500/30 bg-card px-3.5 py-1 font-mono text-xs text-orange-500">
            <Crown className="h-3.5 w-3.5" />
            Simple Transparent Pricing
          </div>

          <h1 className="mt-4 text-3xl font-bold tracking-tight sm:text-5xl">
            3 Days Free – Then <span className="text-orange-500">₹29/Month</span>
          </h1>
          <p className="mx-auto mt-3 max-w-xl font-mono text-xs text-muted-foreground sm:text-sm">
            One straightforward plan with full AI resume design, ATS optimization, and PDF export.
            No hidden tiers or surprise renewals.
          </p>
        </div>

        {/* Single Highlighted Plan Card matching Image 1 Glow Styling */}
        <div className="mx-auto mt-10 max-w-lg">
          <div className="orange-glow-border relative rounded-2xl border border-orange-500/60 bg-card p-7 shadow-2xl">
            <div className="flex items-start justify-between gap-4">
              <div className="flex items-center gap-3">
                <span className="flex h-11 w-11 items-center justify-center rounded-xl border border-orange-500/40 bg-orange-500/15 text-orange-500">
                  <Crown className="h-5 w-5" />
                </span>
                <div>
                  <h2 className="text-xl font-bold text-foreground">ResumeDxAI Pro</h2>
                  <p className="font-mono text-xs text-muted-foreground">
                    3-day free trial, then ₹29/month
                  </p>
                </div>
              </div>
              <span className="rounded-full bg-amber-400 px-3 py-1 font-mono text-[11px] font-bold text-slate-950">
                3 Days Free
              </span>
            </div>

            <div className="mt-6 flex items-baseline gap-2 border-b border-border pb-6">
              <span className="text-4xl font-bold text-foreground">₹0</span>
              <span className="font-mono text-xs text-muted-foreground">for 3 days</span>
              <span className="mx-2 text-muted-foreground">→</span>
              <span className="text-3xl font-bold text-orange-500">₹29</span>
              <span className="font-mono text-xs text-muted-foreground">/month INR</span>
            </div>

            <ul className="mt-6 space-y-3 text-sm">
              {FEATURES.map((feat) => (
                <li key={feat} className="flex items-start gap-2.5 text-foreground">
                  <Check className="mt-0.5 h-4 w-4 shrink-0 text-orange-500" />
                  <span>{feat}</span>
                </li>
              ))}
            </ul>

            <div className="mt-6 rounded-xl border border-border bg-background/70 p-3.5 text-xs leading-relaxed text-muted-foreground">
              <strong className="text-foreground">Billing &amp; Consent Terms:</strong> You are
              never charged during your 3-day free trial. Before activating, you choose whether to
              authorize recurring ₹29/month payments (where supported by UPI/card mandate) or
              renew manually after trial expiry. Cancel anytime in one click from Billing.
            </div>

            <div className="mt-6 flex flex-col gap-2.5 sm:flex-row">
              <Link
                href="/register"
                className="inline-flex h-11 flex-1 items-center justify-center gap-2 rounded-xl bg-orange-500 px-5 font-mono text-sm font-semibold text-white transition-colors hover:bg-orange-600"
              >
                Start 3-Day Free Trial
                <ArrowRight className="h-4 w-4" />
              </Link>
              <Link
                href="/billing"
                className="inline-flex h-11 items-center justify-center rounded-xl border border-border bg-background px-5 font-mono text-xs font-medium text-foreground hover:border-orange-500/50"
              >
                Manage Billing
              </Link>
            </div>
          </div>
        </div>

        {/* 4 Bottom Trust Strip Items (matching Image 1 footer) */}
        <div className="mt-14 grid gap-6 border-t border-border/70 pt-8 sm:grid-cols-2 lg:grid-cols-4">
          <div className="flex items-start gap-3">
            <Zap className="h-5 w-5 shrink-0 text-orange-500" />
            <div>
              <div className="font-mono text-xs font-bold">AI-Powered</div>
              <div className="text-xs text-muted-foreground">Build &amp; format faster via chat</div>
            </div>
          </div>
          <div className="flex items-start gap-3">
            <ShieldCheck className="h-5 w-5 shrink-0 text-orange-500" />
            <div>
              <div className="font-mono text-xs font-bold">ATS Friendly</div>
              <div className="text-xs text-muted-foreground">Clean selectable A4 typography</div>
            </div>
          </div>
          <div className="flex items-start gap-3">
            <Layers className="h-5 w-5 shrink-0 text-orange-500" />
            <div>
              <div className="font-mono text-xs font-bold">5 Pro Templates</div>
              <div className="text-xs text-muted-foreground">Switch layouts without content loss</div>
            </div>
          </div>
          <div className="flex items-start gap-3">
            <Headphones className="h-5 w-5 shrink-0 text-orange-500" />
            <div>
              <div className="font-mono text-xs font-bold">Cancel Anytime</div>
              <div className="text-xs text-muted-foreground">Saved resumes stay safe forever</div>
            </div>
          </div>
        </div>

        {/* FAQ Section */}
        <section className="mt-16">
          <h2 className="text-center text-2xl font-bold">Frequently Asked Questions</h2>
          <div className="mt-6 grid gap-4 sm:grid-cols-2">
            {FAQS.map((item) => (
              <div key={item.q} className="rounded-xl border border-border bg-card p-5">
                <h3 className="text-sm font-bold text-foreground">{item.q}</h3>
                <p className="mt-2 text-xs leading-relaxed text-muted-foreground">{item.a}</p>
              </div>
            ))}
          </div>
        </section>
      </main>
    </div>
  );
}
