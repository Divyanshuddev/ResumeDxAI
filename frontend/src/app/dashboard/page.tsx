"use client";

import React, { useEffect, useState } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import {
  Clock,
  CreditCard,
  FileText,
  Loader2,
  LogOut,
  Moon,
  Plus,
  Sparkles,
  Sun,
  Trash2,
} from "lucide-react";
import { BrandLogo } from "@/components/common/Logo";
import { useTheme } from "@/components/common/ThemeProvider";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { formatDateTime, formatRemainingTime } from "@/lib/utils";
import { authApi, billingApi, resumesApi } from "@/services/api";
import type { ResumeListItem, SubscriptionOut, TemplateId, UserPublic } from "@/types/resume";

const TEMPLATE_OPTIONS: { id: TemplateId; name: string }[] = [
  { id: "modern", name: "Modern Minimal" },
  { id: "corporate", name: "Professional Corporate" },
  { id: "executive", name: "Executive" },
  { id: "technical", name: "Technical / Developer" },
  { id: "creative", name: "Creative Modern" },
];

export default function DashboardPage() {
  const router = useRouter();
  const { theme, toggleTheme } = useTheme();
  const [user, setUser] = useState<UserPublic | null>(null);
  const [resumes, setResumes] = useState<ResumeListItem[]>([]);
  const [sub, setSub] = useState<SubscriptionOut | null>(null);
  const [loading, setLoading] = useState(true);
  const [creating, setCreating] = useState(false);
  const [newTitle, setNewTitle] = useState("");
  const [newTemplate, setNewTemplate] = useState<TemplateId>("modern");
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    let active = true;
    Promise.all([authApi.me(), resumesApi.list(), billingApi.status()])
      .then(([u, list, subscription]) => {
        if (!active) return;
        setUser(u);
        setResumes(list);
        setSub(subscription);
        setLoading(false);
      })
      .catch(() => {
        if (!active) return;
        router.replace("/login");
      });
    return () => {
      active = false;
    };
  }, [router]);

  const handleCreate = async (e: React.FormEvent) => {
    e.preventDefault();
    setCreating(true);
    setError(null);
    try {
      const created = await resumesApi.create({
        title: newTitle.trim() || "Untitled Resume",
        template_id: newTemplate,
      });
      router.push(`/workspace/${created.id}`);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to create resume");
      setCreating(false);
    }
  };

  const handleDelete = async (id: string) => {
    await resumesApi.remove(id);
    setResumes((prev) => prev.filter((r) => r.id !== id));
  };

  const handleLogout = async () => {
    await authApi.logout();
    router.push("/login");
  };

  if (loading) {
    return (
      <div className="bg-tech-grid flex min-h-screen items-center justify-center bg-background">
        <Loader2 className="h-7 w-7 animate-spin text-orange-500" />
      </div>
    );
  }

  return (
    <div className="bg-tech-grid min-h-screen bg-background">
      {/* Top Bar */}
      <header className="border-b border-border bg-card/90 backdrop-blur-md">
        <div className="mx-auto flex h-16 max-w-6xl items-center justify-between px-4 sm:px-6">
          <BrandLogo href="/" />
          <div className="flex items-center gap-2.5">
            <span className="hidden font-mono text-xs text-muted-foreground sm:inline">
              {user?.full_name}
            </span>
            <Link
              href="/billing"
              className="inline-flex h-9 items-center gap-1.5 rounded-lg border border-border bg-background px-3 font-mono text-xs font-medium hover:border-orange-500/60"
            >
              <CreditCard className="h-3.5 w-3.5 text-orange-500" />
              Billing
            </Link>
            <button
              type="button"
              onClick={toggleTheme}
              aria-label="Toggle theme"
              className="flex h-9 w-9 items-center justify-center rounded-lg border border-border bg-background text-muted-foreground hover:text-foreground"
            >
              {theme === "dark" ? <Sun className="h-4 w-4" /> : <Moon className="h-4 w-4" />}
            </button>
            <Button type="button" variant="ghost" size="sm" onClick={() => void handleLogout()}>
              <LogOut className="h-4 w-4" />
              <span className="hidden sm:inline">Sign Out</span>
            </Button>
          </div>
        </div>
      </header>

      <main className="mx-auto max-w-6xl space-y-8 px-4 py-8 sm:px-6">
        {/* Subscription & Free Trial Status Banner (Section 23) */}
        {sub && (
          <div className="flex flex-col justify-between gap-4 rounded-2xl border border-orange-500/40 bg-card p-5 shadow-lg sm:flex-row sm:items-center">
            <div className="space-y-1">
              <div className="flex flex-wrap items-center gap-2">
                <span className="font-mono text-xs font-bold uppercase tracking-wider text-orange-500">
                  {sub.plan_name}
                </span>
                <span className="rounded-full border border-border bg-background px-2.5 py-0.5 font-mono text-[11px] uppercase">
                  Status: {sub.status}
                </span>
                {sub.status === "trialing" && (
                  <span className="inline-flex items-center gap-1 rounded-full bg-orange-500/15 px-2.5 py-0.5 font-mono text-[11px] font-semibold text-orange-500">
                    <Clock className="h-3 w-3" />
                    {formatRemainingTime(sub.trial_remaining_seconds)}
                  </span>
                )}
              </div>
              <p className="text-xs text-muted-foreground">
                {sub.status === "trialing"
                  ? `Your 3-day free trial (₹0, no payment required) is active until ${formatDateTime(sub.trial_end_date)}. After 3 days end, subscribe for ₹29/month.`
                  : sub.status === "active"
                    ? `Active ₹29/month subscription. Next billing date: ${formatDateTime(sub.next_billing_date)}.`
                    : sub.trial_start_date === null
                      ? "Your saved resumes are safe. Start your 3-day free trial (no payment required) to unlock AI editing and PDF export."
                      : "Your 3-day free trial has ended and your saved resumes are preserved. Subscribe for ₹29/month to continue AI editing and PDF export."}
              </p>
            </div>
            {sub.trial_start_date === null ? (
              <Button
                type="button"
                onClick={async () => {
                  const updated = await billingApi.activateTrial({
                    consent_to_terms_and_renewal: true,
                    preferred_payment_method: "manual_after_trial",
                  });
                  setSub(updated);
                }}
                className="h-10 shrink-0 gap-2 rounded-xl font-mono text-xs font-semibold"
              >
                <Sparkles className="h-3.5 w-3.5" />
                Start 3-Day Free Trial (No Payment)
              </Button>
            ) : (
              <Link
                href="/billing"
                className="inline-flex h-10 shrink-0 items-center justify-center gap-2 rounded-xl bg-orange-500 px-4 font-mono text-xs font-semibold text-white hover:bg-orange-600"
              >
                <Sparkles className="h-3.5 w-3.5" />
                {sub.status === "trialing"
                  ? "View Trial Status"
                  : sub.status === "active"
                    ? "Manage Subscription"
                    : "Subscribe ₹29/Month"}
              </Link>
            )}
          </div>
        )}

        {/* Create New Resume */}
        <section className="rounded-2xl border border-border bg-card p-6">
          <h1 className="text-xl font-bold">Your Resumes</h1>
          <p className="mt-1 font-mono text-xs text-muted-foreground">
            Create a resume with AI conversation or open an existing document in the workspace.
          </p>

          <form onSubmit={handleCreate} className="mt-5 flex flex-col gap-3 sm:flex-row">
            <Input
              value={newTitle}
              onChange={(e) => setNewTitle(e.target.value)}
              placeholder="Resume title (e.g., Python AI Engineer)"
              className="flex-1"
            />
            <select
              aria-label="Choose initial template"
              value={newTemplate}
              onChange={(e) => setNewTemplate(e.target.value as TemplateId)}
              className="h-10 rounded-lg border border-input bg-background px-3 text-sm text-foreground focus:outline-none focus:ring-2 focus:ring-orange-500/60"
            >
              {TEMPLATE_OPTIONS.map((tpl) => (
                <option key={tpl.id} value={tpl.id}>
                  {tpl.name}
                </option>
              ))}
            </select>
            <Button type="submit" disabled={creating} className="h-10 shrink-0 font-mono">
              {creating ? <Loader2 className="h-4 w-4 animate-spin" /> : <Plus className="h-4 w-4" />}
              New AI Resume
            </Button>
          </form>
          {error && <p className="mt-2 text-xs text-destructive">{error}</p>}
        </section>

        {/* Saved Resumes Grid */}
        {resumes.length === 0 ? (
          <div className="rounded-2xl border border-dashed border-border bg-card/50 p-10 text-center">
            <FileText className="mx-auto h-9 w-9 text-orange-500" />
            <h2 className="mt-3 text-base font-bold">No resumes yet</h2>
            <p className="mt-1 text-xs text-muted-foreground">
              Click &ldquo;New AI Resume&rdquo; above to launch the AI conversational workspace.
            </p>
          </div>
        ) : (
          <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
            {resumes.map((r) => (
              <div
                key={r.id}
                className="flex flex-col justify-between rounded-2xl border border-border bg-card p-5 transition-colors hover:border-orange-500/50"
              >
                <div>
                  <div className="flex items-start justify-between gap-2">
                    <span className="rounded-md bg-orange-500/15 px-2 py-0.5 font-mono text-[10px] uppercase text-orange-500">
                      {r.template_id}
                    </span>
                    <span className="font-mono text-[10px] text-muted-foreground">
                      v{r.current_version_number}
                    </span>
                  </div>
                  <h3 className="mt-3 text-base font-bold text-foreground">{r.title}</h3>
                  <p className="mt-1 font-mono text-[11px] text-muted-foreground">
                    Saved {formatDateTime(r.last_saved_at)}
                  </p>
                </div>

                <div className="mt-5 flex items-center gap-2">
                  <Link
                    href={`/workspace/${r.id}`}
                    className="inline-flex h-9 flex-1 items-center justify-center rounded-lg bg-orange-500 px-3 font-mono text-xs font-semibold text-white hover:bg-orange-600"
                  >
                    Open Workspace
                  </Link>
                  <Button
                    type="button"
                    variant="outline"
                    size="icon"
                    aria-label={`Delete ${r.title}`}
                    onClick={() => void handleDelete(r.id)}
                    className="h-9 w-9 text-muted-foreground hover:text-destructive"
                  >
                    <Trash2 className="h-4 w-4" />
                  </Button>
                </div>
              </div>
            ))}
          </div>
        )}
      </main>
    </div>
  );
}
