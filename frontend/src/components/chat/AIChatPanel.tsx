"use client";

import React, { useEffect, useRef, useState } from "react";
import Link from "next/link";
import {
  AlertTriangle,
  ArrowUp,
  Briefcase,
  CheckCircle2,
  CreditCard,
  Loader2,
  RotateCcw,
  Sparkles,
  Upload,
  X,
} from "lucide-react";
import { Button } from "@/components/ui/button";
import { useChatStore } from "@/stores/useChatStore";
import { useResumeStore } from "@/stores/useResumeStore";
import { cn } from "@/lib/utils";

const SUGGESTED_PROMPTS = [
  "Create my resume.",
  "Improve my professional summary.",
  "Make my resume ATS-friendly.",
  "Change my resume design.",
  "Improve my project descriptions.",
  "Tailor my resume to a job.",
  "Make it fit on one page.",
];

interface Props {
  resumeId: string;
  onOpenUpload: () => void;
  onOpenJobMatch: () => void;
}

export function AIChatPanel({ resumeId, onOpenUpload, onOpenJobMatch }: Props) {
  const [input, setInput] = useState("");
  const scrollRef = useRef<HTMLDivElement | null>(null);

  const messages = useChatStore((s) => s.messages);
  const isLoading = useChatStore((s) => s.isLoading);
  const isStreaming = useChatStore((s) => s.isStreaming);
  const streamingText = useChatStore((s) => s.streamingText);
  const error = useChatStore((s) => s.error);
  const errorCode = useChatStore((s) => s.errorCode);
  const pendingConfirmations = useChatStore((s) => s.pendingConfirmations);
  const lastPromptForConfirmation = useChatStore((s) => s.lastPromptForConfirmation);
  const sendMessage = useChatStore((s) => s.sendMessage);
  const activateTrialAndRetry = useChatStore((s) => s.activateTrialAndRetry);
  const revertOperation = useChatStore((s) => s.revertOperation);
  const clearPendingConfirmations = useChatStore((s) => s.clearPendingConfirmations);

  const selectedSection = useResumeStore((s) => s.selectedSection);
  const setSelectedSection = useResumeStore((s) => s.setSelectedSection);

  useEffect(() => {
    if (scrollRef.current) {
      scrollRef.current.scrollTop = scrollRef.current.scrollHeight;
    }
  }, [messages.length, streamingText, isStreaming]);

  const handleSubmit = async (e?: React.FormEvent) => {
    e?.preventDefault();
    const text = input.trim();
    if (!text || isStreaming) return;
    setInput("");
    await sendMessage(resumeId, text);
  };

  const handleSuggestion = async (prompt: string) => {
    if (prompt === "Tailor my resume to a job.") {
      onOpenJobMatch();
      return;
    }
    if (isStreaming) return;
    await sendMessage(resumeId, prompt);
  };

  return (
    <div className="flex h-full flex-col bg-card">
      {/* Assistant Sub-header */}
      <div className="flex items-center justify-between border-b border-border px-4 py-2.5">
        <div className="flex items-center gap-2">
          <span className="flex h-6 w-6 items-center justify-center rounded-md bg-orange-500/15 text-orange-500">
            <Sparkles className="h-3.5 w-3.5" />
          </span>
          <div>
            <div className="text-sm font-semibold">AI Resume Architect</div>
            <div className="font-mono text-xs text-muted-foreground">
              Natural-language editing & design
            </div>
          </div>
        </div>
        <div className="flex items-center gap-1.5">
          <Button
            type="button"
            variant="outline"
            size="sm"
            onClick={onOpenUpload}
            className="h-8 gap-1.5 px-3 text-xs"
          >
            <Upload className="h-3.5 w-3.5 text-orange-500" />
            Upload PDF/DOCX
          </Button>
          <Button
            type="button"
            variant="outline"
            size="sm"
            onClick={onOpenJobMatch}
            className="h-8 gap-1.5 px-3 text-xs"
          >
            <Briefcase className="h-3.5 w-3.5 text-orange-500" />
            Job Match
          </Button>
        </div>
      </div>

      {/* Scrollable Message Thread */}
      <div ref={scrollRef} className="slim-scroll flex-1 space-y-4 overflow-y-auto p-4">
        {/* Welcome Card */}
        <div className="rounded-xl border border-orange-500/25 bg-orange-500/5 p-4">
          <div className="flex items-center gap-2 font-mono text-xs font-semibold uppercase tracking-wider text-orange-500">
            <Sparkles className="h-4 w-4" />
            Welcome to ResumeDxAI
          </div>
          <p className="mt-1.5 text-sm leading-relaxed text-muted-foreground">
            <span className="font-medium text-foreground">
              Your Resume. Your Vision. AI-Powered.
            </span>{" "}
            Tell me your career details or give instructions like{" "}
            <span className="text-foreground">&ldquo;Change to a two-column layout&rdquo;</span>,{" "}
            <span className="text-foreground">&ldquo;Move skills above projects&rdquo;</span>, or{" "}
            <span className="text-foreground">&ldquo;Increase my name&apos;s font size&rdquo;</span>.
            I will never invent qualifications or erase content without your approval.
          </p>
        </div>

        {/* Suggested Prompt Chips */}
        <div className="flex flex-wrap gap-2">
          {SUGGESTED_PROMPTS.map((prompt) => (
            <button
              key={prompt}
              type="button"
              disabled={isStreaming}
              onClick={() => void handleSuggestion(prompt)}
              className="rounded-full border border-border bg-background/70 px-3 py-1.5 text-xs text-muted-foreground transition-colors hover:border-orange-500/60 hover:text-foreground disabled:opacity-50"
            >
              {prompt}
            </button>
          ))}
        </div>

        {isLoading && (
          <div className="flex items-center gap-2 text-sm text-muted-foreground">
            <Loader2 className="h-4 w-4 animate-spin text-orange-500" />
            Loading conversation history...
          </div>
        )}

        {/* Messages */}
        {messages.map((msg) => {
          const isUser = msg.role === "user";
          const appliedOps = msg.metadata?.applied_operations ?? [];
          const suggestions = msg.metadata?.suggestions ?? [];
          const missingQs = msg.metadata?.missing_info_questions ?? [];
          const atsWarnings = msg.metadata?.ats_warnings ?? [];

          return (
            <div
              key={msg.id}
              className={cn("flex flex-col gap-1.5", isUser ? "items-end" : "items-start")}
            >
              <div
                className={cn(
                  "max-w-[92%] rounded-xl px-4 py-3 text-[15px] leading-relaxed",
                  isUser
                    ? "bg-orange-500 text-white"
                    : "border border-border bg-background/90 text-foreground"
                )}
              >
                <p className="whitespace-pre-wrap">{msg.content}</p>

                {/* Applied Change Summaries + Per-Op Undo */}
                {!isUser && appliedOps.length > 0 && (
                  <div className="mt-3 space-y-1.5 border-t border-border/70 pt-2.5">
                    <div className="font-mono text-[11px] uppercase tracking-wider text-orange-500">
                      Applied Changes
                    </div>
                    {appliedOps.map((op) => (
                      <div
                        key={op.id}
                        className="flex items-center justify-between gap-2 rounded-md bg-muted/60 px-2.5 py-1.5 text-xs"
                      >
                        <span className="flex items-center gap-1.5 text-foreground">
                          <CheckCircle2 className="h-3.5 w-3.5 shrink-0 text-emerald-500" />
                          <span>{op.explanation}</span>
                        </span>
                        <button
                          type="button"
                          onClick={() => void revertOperation(resumeId, op.id)}
                          title="Revert this AI change"
                          className="inline-flex shrink-0 items-center gap-1 rounded border border-border bg-card px-2 py-0.5 font-mono text-[11px] text-muted-foreground hover:border-orange-500/60 hover:text-foreground"
                        >
                          <RotateCcw className="h-3 w-3" />
                          Undo
                        </button>
                      </div>
                    ))}
                  </div>
                )}

                {/* Missing info questions */}
                {!isUser && missingQs.length > 0 && (
                  <div className="mt-2.5 border-t border-border/60 pt-2.5 text-xs text-muted-foreground">
                    <div className="font-mono text-[11px] uppercase tracking-wider text-foreground">
                      Info needed from you
                    </div>
                    <ul className="mt-1 list-disc space-y-1 pl-4">
                      {missingQs.map((q, idx) => (
                        <li key={idx}>{q}</li>
                      ))}
                    </ul>
                  </div>
                )}

                {/* Suggestions / ATS Warnings */}
                {!isUser && (suggestions.length > 0 || atsWarnings.length > 0) && (
                  <div className="mt-2.5 border-t border-border/60 pt-2.5 text-xs text-muted-foreground">
                    {atsWarnings.map((w, idx) => (
                      <div key={`w-${idx}`} className="flex items-start gap-1.5 text-amber-500">
                        <AlertTriangle className="mt-0.5 h-3.5 w-3.5 shrink-0" />
                        <span>{w}</span>
                      </div>
                    ))}
                    {suggestions.slice(0, 2).map((s, idx) => (
                      <div key={`s-${idx}`} className="mt-1 text-xs text-muted-foreground">
                        • {s}
                      </div>
                    ))}
                  </div>
                )}
              </div>
            </div>
          );
        })}

        {/* Streaming Bubble */}
        {isStreaming && (
          <div className="flex items-start">
            <div className="max-w-[92%] rounded-xl border border-orange-500/30 bg-background/90 px-4 py-3 text-[15px] leading-relaxed">
              <div className="mb-1 flex items-center gap-1.5 font-mono text-xs text-orange-500">
                <Loader2 className="h-3.5 w-3.5 animate-spin" />
                Applying structured edits...
              </div>
              <p className="whitespace-pre-wrap text-foreground">
                {streamingText || "Analyzing your request..."}
              </p>
            </div>
          </div>
        )}

        {/* Destructive Removal Confirmation Banner */}
        {pendingConfirmations.length > 0 && lastPromptForConfirmation && (
          <div className="rounded-xl border border-amber-500/40 bg-amber-500/10 p-3.5 text-sm">
            <div className="font-semibold text-amber-500">Confirmation Required</div>
            {pendingConfirmations.map((c, idx) => (
              <p key={idx} className="mt-1 text-foreground">
                {c.confirmation_prompt}
              </p>
            ))}
            <div className="mt-3 flex items-center gap-2">
              <Button
                type="button"
                size="sm"
                variant="destructive"
                className="h-8 text-xs"
                onClick={() => {
                  const p = lastPromptForConfirmation;
                  clearPendingConfirmations();
                  void sendMessage(resumeId, p, true);
                }}
              >
                Confirm Removal
              </Button>
              <Button
                type="button"
                size="sm"
                variant="outline"
                className="h-8 text-xs"
                onClick={clearPendingConfirmations}
              >
                Keep Content
              </Button>
            </div>
          </div>
        )}

        {/* Error / Trial / Subscription Gate Banner */}
        {error && (
          <div className="rounded-xl border border-destructive/40 bg-destructive/10 p-3.5 text-sm">
            <p className="font-medium text-destructive">{error}</p>
            {errorCode === "TRIAL_AVAILABLE" && (
              <Button
                type="button"
                size="sm"
                onClick={() => void activateTrialAndRetry(resumeId)}
                className="mt-2.5 h-9 gap-1.5 font-mono text-xs"
              >
                <Sparkles className="h-3.5 w-3.5" />
                Start 3-Day Free Trial (No Payment) &amp; Retry
              </Button>
            )}
            {errorCode === "SUBSCRIPTION_REQUIRED" && (
              <Link
                href="/billing"
                className="mt-2.5 inline-flex items-center gap-1.5 rounded-md bg-orange-500 px-3.5 py-2 font-mono text-xs font-semibold text-white hover:bg-orange-600"
              >
                <CreditCard className="h-3.5 w-3.5" />
                Subscribe ₹29/Month to Continue
              </Link>
            )}
          </div>
        )}
      </div>

      {/* Message Input Dock */}
      <form onSubmit={handleSubmit} className="border-t border-border bg-card p-3.5">
        {selectedSection && (
          <div className="mb-2 flex items-center justify-between rounded-md border border-orange-500/30 bg-orange-500/10 px-3 py-1.5 font-mono text-xs text-orange-500">
            <span>Targeting section: {selectedSection}</span>
            <button
              type="button"
              onClick={() => setSelectedSection(null)}
              aria-label="Clear targeted section"
            >
              <X className="h-3.5 w-3.5" />
            </button>
          </div>
        )}
        <div className="flex items-end gap-2">
          <textarea
            rows={2}
            value={input}
            onChange={(e) => setInput(e.target.value)}
            onKeyDown={(e) => {
              if (e.key === "Enter" && !e.shiftKey) {
                e.preventDefault();
                void handleSubmit();
              }
            }}
            placeholder="Describe changes (e.g., 'Use a two-column layout' or 'Add Python and FastAPI to skills')..."
            className="min-h-[60px] flex-1 resize-none rounded-xl border border-input bg-background/70 px-3.5 py-2.5 text-[15px] text-foreground placeholder:text-muted-foreground focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-orange-500/60"
          />
          <Button
            type="submit"
            size="icon"
            disabled={isStreaming || !input.trim()}
            aria-label="Send message"
            className="h-11 w-11 shrink-0 rounded-xl"
          >
            {isStreaming ? (
              <Loader2 className="h-4 w-4 animate-spin" />
            ) : (
              <ArrowUp className="h-4 w-4" />
            )}
          </Button>
        </div>
      </form>
    </div>
  );
}
