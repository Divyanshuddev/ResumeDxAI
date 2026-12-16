"use client";

import React, { useCallback, useEffect, useState } from "react";
import dynamic from "next/dynamic";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { CreditCard, FileText, Loader2, MessageSquare, X } from "lucide-react";
import { AIChatPanel } from "@/components/chat/AIChatPanel";
import { WorkspaceHeader } from "@/components/editor/WorkspaceHeader";
import { ResumePreviewPanel } from "@/components/preview/ResumePreviewPanel";
import { resumesApi } from "@/services/api";
import { useChatStore } from "@/stores/useChatStore";
import { useResumeStore } from "@/stores/useResumeStore";
import { cn } from "@/lib/utils";

const UploadResumeModal = dynamic(
  () => import("@/components/editor/UploadResumeModal").then((m) => m.UploadResumeModal),
  { ssr: false }
);
const JobMatchModal = dynamic(
  () => import("@/components/editor/JobMatchModal").then((m) => m.JobMatchModal),
  { ssr: false }
);
const VersionHistoryDrawer = dynamic(
  () => import("@/components/editor/VersionHistoryDrawer").then((m) => m.VersionHistoryDrawer),
  { ssr: false }
);

export function WorkspaceShell({ resumeId }: { resumeId: string }) {
  const router = useRouter();
  const [loading, setLoading] = useState(true);
  const [loadError, setLoadError] = useState<string | null>(null);
  const [leftRatio, setLeftRatio] = useState(40);
  const [mobileTab, setMobileTab] = useState<"chat" | "preview">("chat");

  const [uploadOpen, setUploadOpen] = useState(false);
  const [jobMatchOpen, setJobMatchOpen] = useState(false);
  const [historyOpen, setHistoryOpen] = useState(false);
  const [paywallMsg, setPaywallMsg] = useState<string | null>(null);

  const setResume = useResumeStore((s) => s.setResume);
  const undo = useResumeStore((s) => s.undo);
  const redo = useResumeStore((s) => s.redo);
  const loadHistory = useChatStore((s) => s.loadHistory);
  const resetChat = useChatStore((s) => s.reset);

  useEffect(() => {
    let active = true;
    setLoading(true);
    setLoadError(null);
    resetChat();

    Promise.all([resumesApi.get(resumeId), loadHistory(resumeId)])
      .then(([res]) => {
        if (!active) return;
        setResume(res);
        setLoading(false);
      })
      .catch((err) => {
        if (!active) return;
        const status = (err as { status?: number })?.status;
        if (status === 401) {
          router.replace("/login");
          return;
        }
        setLoadError(err instanceof Error ? err.message : "Unable to load workspace.");
        setLoading(false);
      });

    return () => {
      active = false;
    };
  }, [resumeId, loadHistory, resetChat, setResume, router]);

  useEffect(() => {
    const onKeyDown = (e: KeyboardEvent) => {
      const target = e.target as HTMLElement | null;
      if (target && (target.tagName === "INPUT" || target.tagName === "TEXTAREA")) return;
      if ((e.metaKey || e.ctrlKey) && e.key.toLowerCase() === "z") {
        e.preventDefault();
        if (e.shiftKey) {
          void redo();
        } else {
          void undo();
        }
      }
    };
    window.addEventListener("keydown", onKeyDown);
    return () => window.removeEventListener("keydown", onKeyDown);
  }, [undo, redo]);

  const startResize = useCallback((e: React.MouseEvent) => {
    e.preventDefault();
    const onMove = (moveEvent: MouseEvent) => {
      const pct = (moveEvent.clientX / window.innerWidth) * 100;
      setLeftRatio(Math.min(55, Math.max(30, pct)));
    };
    const onUp = () => {
      window.removeEventListener("mousemove", onMove);
      window.removeEventListener("mouseup", onUp);
    };
    window.addEventListener("mousemove", onMove);
    window.addEventListener("mouseup", onUp);
  }, []);

  if (loading) {
    return (
      <div className="bg-tech-grid flex h-screen flex-col items-center justify-center bg-background px-4">
        <div className="rounded-xl border border-orange-500/30 bg-card p-6 text-center shadow-xl">
          <Loader2 className="mx-auto h-7 w-7 animate-spin text-orange-500" />
          <div className="mt-3 font-mono text-xs uppercase tracking-widest text-foreground">
            Loading ResumeDxAI Workspace...
          </div>
          <div className="mt-2 h-1.5 w-52 overflow-hidden rounded-full bg-secondary">
            <div className="h-full w-2/3 animate-pulse rounded-full bg-orange-500" />
          </div>
        </div>
      </div>
    );
  }

  if (loadError) {
    return (
      <div className="flex h-screen flex-col items-center justify-center gap-3 bg-background p-6 text-center">
        <p className="text-sm font-medium text-destructive">{loadError}</p>
        <Link
          href="/dashboard"
          className="rounded-lg bg-orange-500 px-4 py-2 text-xs font-semibold text-white"
        >
          Back to Dashboard
        </Link>
      </div>
    );
  }

  return (
    <div className="flex h-screen flex-col overflow-hidden bg-background">
      <WorkspaceHeader
        onOpenHistory={() => setHistoryOpen(true)}
        onSubscriptionRequired={(msg) => setPaywallMsg(msg)}
      />

      {paywallMsg && (
        <div className="flex items-center justify-between border-b border-orange-500/30 bg-orange-500/10 px-4 py-2 text-xs">
          <span className="text-foreground">{paywallMsg}</span>
          <div className="flex items-center gap-2">
            <Link
              href="/billing"
              className="inline-flex items-center gap-1 rounded bg-orange-500 px-2.5 py-1 font-mono text-[11px] font-semibold text-white"
            >
              <CreditCard className="h-3 w-3" />
              Go to Billing
            </Link>
            <button type="button" onClick={() => setPaywallMsg(null)} aria-label="Dismiss notice">
              <X className="h-3.5 w-3.5 text-muted-foreground" />
            </button>
          </div>
        </div>
      )}

      {/* Mobile Tab Switcher */}
      <div className="grid grid-cols-2 border-b border-border bg-card lg:hidden">
        <button
          type="button"
          onClick={() => setMobileTab("chat")}
          className={cn(
            "flex items-center justify-center gap-1.5 py-2.5 font-mono text-xs font-medium",
            mobileTab === "chat"
              ? "border-b-2 border-orange-500 text-orange-500"
              : "text-muted-foreground"
          )}
        >
          <MessageSquare className="h-3.5 w-3.5" />
          AI Assistant
        </button>
        <button
          type="button"
          onClick={() => setMobileTab("preview")}
          className={cn(
            "flex items-center justify-center gap-1.5 py-2.5 font-mono text-xs font-medium",
            mobileTab === "preview"
              ? "border-b-2 border-orange-500 text-orange-500"
              : "text-muted-foreground"
          )}
        >
          <FileText className="h-3.5 w-3.5" />
          Live Preview
        </button>
      </div>

      {/* Main Split Workspace: Left AI Chatbot (~40%) | Right Live Resume Preview (~60%) */}
      <div
        style={{ "--left-panel-width": `${leftRatio}%` } as React.CSSProperties}
        className="flex min-h-0 flex-1 overflow-hidden"
      >
        <aside
          className={cn(
            "h-full min-h-0 w-full shrink-0 overflow-hidden border-r border-border lg:block lg:w-[var(--left-panel-width)]",
            mobileTab === "chat" ? "block" : "hidden"
          )}
        >
          <AIChatPanel
            resumeId={resumeId}
            onOpenUpload={() => setUploadOpen(true)}
            onOpenJobMatch={() => setJobMatchOpen(true)}
          />
        </aside>

        {/* Desktop Drag Handle */}
        <div
          role="separator"
          aria-orientation="vertical"
          aria-label="Resize workspace panels"
          onMouseDown={startResize}
          className="hidden w-1.5 shrink-0 cursor-col-resize bg-border/50 transition-colors hover:bg-orange-500/70 lg:block"
        />

        <main
          className={cn(
            "h-full min-h-0 min-w-0 flex-1 overflow-hidden lg:block",
            mobileTab === "preview" ? "block" : "hidden"
          )}
        >
          <ResumePreviewPanel />
        </main>
      </div>

      {uploadOpen && (
        <UploadResumeModal
          resumeId={resumeId}
          open={uploadOpen}
          onClose={() => setUploadOpen(false)}
        />
      )}
      {jobMatchOpen && (
        <JobMatchModal
          resumeId={resumeId}
          open={jobMatchOpen}
          onClose={() => setJobMatchOpen(false)}
        />
      )}
      {historyOpen && (
        <VersionHistoryDrawer
          resumeId={resumeId}
          open={historyOpen}
          onClose={() => setHistoryOpen(false)}
        />
      )}
    </div>
  );
}
