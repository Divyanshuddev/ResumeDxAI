"use client";

import React, { useState } from "react";
import { AlertTriangle, CheckCircle2, FileUp, Loader2, X } from "lucide-react";
import { Button } from "@/components/ui/button";
import { uploadsApi } from "@/services/api";
import { useResumeStore } from "@/stores/useResumeStore";
import type { ParsedResumeResponse } from "@/types/resume";

interface Props {
  resumeId: string;
  open: boolean;
  onClose: () => void;
}

export function UploadResumeModal({ resumeId, open, onClose }: Props) {
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [parsed, setParsed] = useState<ParsedResumeResponse | null>(null);

  const resume = useResumeStore((s) => s.resume);
  const patchSectionLocal = useResumeStore((s) => s.patchSectionLocal);
  const flushSave = useResumeStore((s) => s.flushSave);

  if (!open) return null;

  const handleFileChange = async (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    if (!file) return;
    setLoading(true);
    setError(null);
    setParsed(null);
    try {
      const result = await uploadsApi.uploadResume(file, resumeId);
      setParsed(result);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to parse resume file.");
    } finally {
      setLoading(false);
    }
  };

  const handleApplyImported = async () => {
    if (!parsed || !resume) return;
    const p = parsed.parsed_data;
    patchSectionLocal({
      personalInfo: {
        ...resume.data.personalInfo,
        fullName: p.personalInfo.fullName || resume.data.personalInfo.fullName,
        jobTitle: p.personalInfo.jobTitle || resume.data.personalInfo.jobTitle,
        email: p.personalInfo.email || resume.data.personalInfo.email,
        phone: p.personalInfo.phone || resume.data.personalInfo.phone,
        location: p.personalInfo.location || resume.data.personalInfo.location,
        linkedin: p.personalInfo.linkedin || resume.data.personalInfo.linkedin,
        portfolio: p.personalInfo.portfolio || resume.data.personalInfo.portfolio,
      },
      summary: p.summary || resume.data.summary,
      experience: p.experience.length ? p.experience : resume.data.experience,
      education: p.education.length ? p.education : resume.data.education,
      skills: p.skills.length ? p.skills : resume.data.skills,
      projects: p.projects.length ? p.projects : resume.data.projects,
      certifications: p.certifications.length ? p.certifications : resume.data.certifications,
      achievements: p.achievements.length ? p.achievements : resume.data.achievements,
      languages: p.languages.length ? p.languages : resume.data.languages,
    });
    await flushSave(`Imported parsed resume from ${parsed.filename}`);
    onClose();
  };

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/70 p-4 backdrop-blur-sm">
      <div className="w-full max-w-2xl rounded-2xl border border-border bg-card p-6 shadow-2xl">
        <div className="flex items-center justify-between border-b border-border pb-3">
          <div className="flex items-center gap-2">
            <FileUp className="h-5 w-5 text-orange-500" />
            <h2 className="text-base font-bold">Upload & Verify Existing Resume</h2>
          </div>
          <button type="button" onClick={onClose} aria-label="Close upload modal">
            <X className="h-4 w-4 text-muted-foreground hover:text-foreground" />
          </button>
        </div>

        <div className="mt-4 space-y-4">
          <label className="flex cursor-pointer flex-col items-center justify-center rounded-xl border-2 border-dashed border-border bg-background/50 p-6 text-center transition-colors hover:border-orange-500/60">
            <FileUp className="mb-2 h-7 w-7 text-orange-500" />
            <span className="text-sm font-medium">Choose a PDF (.pdf) or Word (.docx) file</span>
            <span className="mt-1 font-mono text-[11px] text-muted-foreground">
              Max 10 MB · Text & scanned OCR supported · Private encrypted storage
            </span>
            <input
              type="file"
              accept=".pdf,.docx,application/pdf,application/vnd.openxmlformats-officedocument.wordprocessingml.document"
              onChange={handleFileChange}
              className="hidden"
            />
          </label>

          {loading && (
            <div className="flex items-center gap-2 text-xs text-muted-foreground">
              <Loader2 className="h-4 w-4 animate-spin text-orange-500" />
              Extracting structured resume sections...
            </div>
          )}

          {error && (
            <div className="rounded-lg border border-destructive/40 bg-destructive/10 p-3 text-xs text-destructive">
              {error}
            </div>
          )}

          {parsed && (
            <div className="max-h-[45vh] space-y-3 overflow-y-auto rounded-xl border border-border bg-background/60 p-4 text-xs">
              <div className="flex flex-wrap items-center justify-between gap-2">
                <span className="flex items-center gap-1.5 font-semibold text-emerald-500">
                  <CheckCircle2 className="h-4 w-4" />
                  Parsed {parsed.filename} ({parsed.extraction_method})
                </span>
                <span className="rounded-full border border-border px-2 py-0.5 font-mono text-[10px] uppercase">
                  Confidence: {parsed.confidence}
                </span>
              </div>

              {parsed.warnings.length > 0 && (
                <div className="space-y-1 rounded-lg border border-amber-500/40 bg-amber-500/10 p-2.5 text-amber-400">
                  {parsed.warnings.map((w, idx) => (
                    <div key={idx} className="flex items-start gap-1.5">
                      <AlertTriangle className="mt-0.5 h-3.5 w-3.5 shrink-0" />
                      <span>{w}</span>
                    </div>
                  ))}
                </div>
              )}

              {parsed.uncertain_fields.length > 0 && (
                <div className="text-muted-foreground">
                  <span className="font-medium text-foreground">Fields needing verification:</span>{" "}
                  {parsed.uncertain_fields.join(", ")}
                </div>
              )}

              <div className="grid gap-2 sm:grid-cols-2">
                <div>
                  <span className="font-mono text-[10px] uppercase text-muted-foreground">Name</span>
                  <div className="font-medium">{parsed.parsed_data.personalInfo.fullName || "—"}</div>
                </div>
                <div>
                  <span className="font-mono text-[10px] uppercase text-muted-foreground">Email</span>
                  <div className="font-medium">{parsed.parsed_data.personalInfo.email || "—"}</div>
                </div>
                <div>
                  <span className="font-mono text-[10px] uppercase text-muted-foreground">Skills</span>
                  <div>{parsed.parsed_data.skills.slice(0, 10).join(", ") || "—"}</div>
                </div>
                <div>
                  <span className="font-mono text-[10px] uppercase text-muted-foreground">
                    Experience / Education
                  </span>
                  <div>
                    {parsed.parsed_data.experience.length} roles · {parsed.parsed_data.education.length} education entries
                  </div>
                </div>
              </div>

              <div>
                <span className="font-mono text-[10px] uppercase text-muted-foreground">
                  Raw Extracted Preview
                </span>
                <pre className="mt-1 max-h-28 overflow-auto rounded border border-border bg-card p-2 font-mono text-[10px] text-muted-foreground whitespace-pre-wrap">
                  {parsed.raw_text_preview}
                </pre>
              </div>
            </div>
          )}
        </div>

        <div className="mt-5 flex justify-end gap-2">
          <Button type="button" variant="outline" onClick={onClose}>
            Cancel
          </Button>
          <Button type="button" disabled={!parsed} onClick={() => void handleApplyImported()}>
            Import Verified Content
          </Button>
        </div>
      </div>
    </div>
  );
}
