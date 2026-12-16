"use client";

import React, { useState } from "react";
import Link from "next/link";
import { Briefcase, CheckCircle2, CreditCard, Loader2, Sparkles, X } from "lucide-react";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { ApiError, resumesApi } from "@/services/api";
import { useResumeStore } from "@/stores/useResumeStore";
import type { JobMatchReport } from "@/types/resume";

interface Props {
  resumeId: string;
  open: boolean;
  onClose: () => void;
}

export function JobMatchModal({ resumeId, open, onClose }: Props) {
  const [targetRole, setTargetRole] = useState("");
  const [jd, setJd] = useState("");
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [errorCode, setErrorCode] = useState<string | null>(null);
  const [report, setReport] = useState<JobMatchReport | null>(null);

  const setResume = useResumeStore((s) => s.setResume);

  if (!open) return null;

  const runAnalysis = async (applyTailoring: boolean) => {
    if (jd.trim().length < 30) {
      setError("Please paste at least 30 characters of the job description.");
      return;
    }
    setLoading(true);
    setError(null);
    setErrorCode(null);
    try {
      const res = await resumesApi.jobMatch(resumeId, {
        job_description: jd,
        target_role: targetRole.trim() || undefined,
        apply_truthful_tailoring: applyTailoring,
      });
      setReport(res);
      if (res.updated_resume) {
        setResume(res.updated_resume);
      }
    } catch (err) {
      const apiErr = err instanceof ApiError ? err : null;
      setError(err instanceof Error ? err.message : "Job matching failed.");
      setErrorCode(apiErr?.code ?? null);
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/70 p-4 backdrop-blur-sm">
      <div className="w-full max-w-2xl rounded-2xl border border-border bg-card p-6 shadow-2xl">
        <div className="flex items-center justify-between border-b border-border pb-3">
          <div className="flex items-center gap-2">
            <Briefcase className="h-5 w-5 text-orange-500" />
            <h2 className="text-base font-bold">Job Description Matching & ATS Report</h2>
          </div>
          <button type="button" onClick={onClose} aria-label="Close job match modal">
            <X className="h-4 w-4 text-muted-foreground hover:text-foreground" />
          </button>
        </div>

        <div className="mt-4 space-y-3">
          <Input
            value={targetRole}
            onChange={(e) => setTargetRole(e.target.value)}
            placeholder="Target Role (e.g., Python AI Engineer)"
          />
          <textarea
            rows={5}
            value={jd}
            onChange={(e) => setJd(e.target.value)}
            placeholder="Paste the full job description here..."
            className="w-full rounded-xl border border-input bg-background/70 p-3 text-xs text-foreground placeholder:text-muted-foreground focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-orange-500/60"
          />

          {error && (
            <div className="rounded-lg border border-destructive/40 bg-destructive/10 p-3 text-xs text-destructive">
              <p>{error}</p>
              {errorCode === "SUBSCRIPTION_REQUIRED" && (
                <Link
                  href="/billing"
                  className="mt-2 inline-flex items-center gap-1.5 rounded-md bg-orange-500 px-3 py-1.5 font-mono text-[11px] font-semibold text-white"
                >
                  <CreditCard className="h-3.5 w-3.5" />
                  Upgrade / Activate 3-Day Trial
                </Link>
              )}
            </div>
          )}

          {report && (
            <div className="max-h-[42vh] space-y-3 overflow-y-auto rounded-xl border border-border bg-background/60 p-4 text-xs">
              <div className="flex items-center justify-between">
                <div>
                  <div className="font-mono text-[10px] uppercase text-muted-foreground">Target Role</div>
                  <div className="text-sm font-bold">{report.target_role}</div>
                </div>
                <div className="rounded-xl border border-orange-500/40 bg-orange-500/15 px-3 py-1.5 text-center">
                  <div className="font-mono text-[10px] uppercase text-orange-400">ATS Alignment</div>
                  <div className="text-lg font-bold text-orange-500">
                    {report.ats_compatibility_score}%
                  </div>
                </div>
              </div>

              <p className="rounded-md bg-muted/60 px-2.5 py-1.5 text-[11px] text-muted-foreground">
                {report.disclaimer}
              </p>

              <div className="grid gap-3 sm:grid-cols-2">
                <div>
                  <div className="font-mono text-[10px] uppercase text-emerald-500">
                    Matched Skills ({report.matched_skills.length})
                  </div>
                  <p className="mt-1 text-foreground">
                    {report.matched_skills.join(", ") || "None detected yet"}
                  </p>
                </div>
                <div>
                  <div className="font-mono text-[10px] uppercase text-amber-500">
                    Missing From Resume ({report.missing_skills.length})
                  </div>
                  <p className="mt-1 text-foreground">
                    {report.missing_skills.join(", ") || "No missing core keywords"}
                  </p>
                </div>
              </div>

              {report.recommended_improvements.length > 0 && (
                <div>
                  <div className="font-mono text-[10px] uppercase text-muted-foreground">
                    Recommendations
                  </div>
                  <ul className="mt-1 list-disc space-y-1 pl-4 text-foreground">
                    {report.recommended_improvements.map((rec, idx) => (
                      <li key={idx}>{rec}</li>
                    ))}
                  </ul>
                </div>
              )}

              {report.tailored_applied && (
                <div className="flex items-center gap-1.5 text-emerald-500">
                  <CheckCircle2 className="h-4 w-4" />
                  <span>
                    Truthfully tailored summary applied (your previous version is safely preserved in Version History).
                  </span>
                </div>
              )}
            </div>
          )}
        </div>

        <div className="mt-5 flex flex-wrap justify-end gap-2">
          <Button type="button" variant="outline" onClick={onClose}>
            Close
          </Button>
          <Button
            type="button"
            variant="secondary"
            disabled={loading}
            onClick={() => void runAnalysis(false)}
          >
            {loading && <Loader2 className="h-3.5 w-3.5 animate-spin" />}
            Analyze ATS Match
          </Button>
          <Button type="button" disabled={loading} onClick={() => void runAnalysis(true)}>
            <Sparkles className="h-3.5 w-3.5" />
            Tailor Resume Truthfully
          </Button>
        </div>
      </div>
    </div>
  );
}
