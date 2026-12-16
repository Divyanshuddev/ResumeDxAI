"use client";

import React, { useEffect, useState } from "react";
import Link from "next/link";
import {
  CheckCircle2,
  CreditCard,
  Download,
  History,
  LayoutTemplate,
  Loader2,
  Moon,
  Redo2,
  Sun,
  Undo2,
  User as UserIcon,
  ZoomIn,
  ZoomOut,
} from "lucide-react";
import { BrandLogo } from "@/components/common/Logo";
import { useTheme } from "@/components/common/ThemeProvider";
import { Button } from "@/components/ui/button";
import { ApiError, resumesApi } from "@/services/api";
import { useResumeStore } from "@/stores/useResumeStore";
import type { TemplateId } from "@/types/resume";

const TEMPLATES: { id: TemplateId; label: string }[] = [
  { id: "modern", label: "Modern Minimal" },
  { id: "corporate", label: "Professional Corporate" },
  { id: "executive", label: "Executive" },
  { id: "technical", label: "Technical / Developer" },
  { id: "creative", label: "Creative Modern" },
];

interface Props {
  onOpenHistory: () => void;
  onSubscriptionRequired: (message: string) => void;
}

export function WorkspaceHeader({ onOpenHistory, onSubscriptionRequired }: Props) {
  const { theme, toggleTheme } = useTheme();
  const resume = useResumeStore((s) => s.resume);
  const saveStatus = useResumeStore((s) => s.saveStatus);
  const zoom = useResumeStore((s) => s.zoom);
  const setZoom = useResumeStore((s) => s.setZoom);
  const setTitleLocal = useResumeStore((s) => s.setTitleLocal);
  const saveTitle = useResumeStore((s) => s.saveTitle);
  const switchTemplate = useResumeStore((s) => s.switchTemplate);
  const undo = useResumeStore((s) => s.undo);
  const redo = useResumeStore((s) => s.redo);

  const [titleDraft, setTitleDraft] = useState(resume?.title || "");
  const [exporting, setExporting] = useState(false);

  useEffect(() => {
    if (resume?.title !== undefined) {
      setTitleDraft(resume.title);
    }
  }, [resume?.title]);

  const handleDownloadPdf = async () => {
    if (!resume) return;
    setExporting(true);
    try {
      const blob = await resumesApi.exportPdf(resume.id);
      const url = URL.createObjectURL(blob);
      const a = document.createElement("a");
      a.href = url;
      a.download = `${resume.title.replace(/[^A-Za-z0-9._-]+/g, "_") || "ResumeDxAI"}.pdf`;
      document.body.appendChild(a);
      a.click();
      a.remove();
      URL.revokeObjectURL(url);
    } catch (err) {
      if (err instanceof ApiError && err.status === 402) {
        onSubscriptionRequired(err.message);
      } else {
        onSubscriptionRequired(
          err instanceof Error ? `PDF export failed: ${err.message}` : "PDF export failed."
        );
      }
    } finally {
      setExporting(false);
    }
  };

  return (
    <header className="flex flex-wrap items-center justify-between gap-2 border-b border-border bg-card px-3 py-2 sm:px-4">
      {/* Left: Logo + Editable Resume Title + Save Status */}
      <div className="flex items-center gap-3">
        <BrandLogo href="/dashboard" compact />
        <div className="hidden h-5 w-px bg-border sm:block" />
        <input
          type="text"
          aria-label="Current resume name"
          value={titleDraft}
          onChange={(e) => {
            setTitleDraft(e.target.value);
            setTitleLocal(e.target.value);
          }}
          onBlur={() => {
            if (titleDraft.trim() && titleDraft.trim() !== resume?.title) {
              void saveTitle(titleDraft);
            }
          }}
          className="w-36 rounded-md border border-transparent bg-transparent px-2 py-1 text-sm font-semibold text-foreground hover:border-border focus:border-orange-500 focus:bg-background focus:outline-none sm:w-52"
        />
        <span className="hidden items-center gap-1 font-mono text-[11px] text-muted-foreground md:inline-flex">
          {saveStatus === "saving" ? (
            <>
              <Loader2 className="h-3 w-3 animate-spin text-orange-500" />
              Saving...
            </>
          ) : saveStatus === "error" ? (
            <span className="text-destructive">Save error</span>
          ) : saveStatus === "unsaved" ? (
            <span>Unsaved</span>
          ) : (
            <>
              <CheckCircle2 className="h-3 w-3 text-emerald-500" />
              Saved v{resume?.current_version_number ?? 1}
            </>
          )}
        </span>
      </div>

      {/* Right: Undo/Redo, Template, Zoom, History, PDF Export, Profile */}
      <div className="flex flex-wrap items-center gap-1.5">
        <Button
          type="button"
          variant="ghost"
          size="icon"
          onClick={() => void undo()}
          title="Undo (Ctrl+Z)"
          aria-label="Undo"
          className="h-8 w-8"
        >
          <Undo2 className="h-4 w-4" />
        </Button>
        <Button
          type="button"
          variant="ghost"
          size="icon"
          onClick={() => void redo()}
          title="Redo (Ctrl+Shift+Z)"
          aria-label="Redo"
          className="h-8 w-8"
        >
          <Redo2 className="h-4 w-4" />
        </Button>
        <Button
          type="button"
          variant="ghost"
          size="sm"
          onClick={onOpenHistory}
          className="h-8 gap-1 px-2.5 text-xs"
        >
          <History className="h-3.5 w-3.5" />
          <span className="hidden lg:inline">Versions</span>
        </Button>

        {/* Template Selector */}
        <div className="flex items-center gap-1 rounded-lg border border-border bg-background px-2">
          <LayoutTemplate className="h-3.5 w-3.5 text-orange-500" />
          <select
            aria-label="Template selector"
            value={resume?.data.layout.template || "modern"}
            onChange={(e) => void switchTemplate(e.target.value as TemplateId)}
            className="h-8 bg-transparent text-xs font-medium text-foreground focus:outline-none"
          >
            {TEMPLATES.map((t) => (
              <option key={t.id} value={t.id} className="bg-card text-foreground">
                {t.label}
              </option>
            ))}
          </select>
        </div>

        {/* Zoom Controls */}
        <div className="hidden items-center gap-0.5 rounded-lg border border-border bg-background px-1 sm:flex">
          <button
            type="button"
            aria-label="Zoom out"
            onClick={() => setZoom(zoom - 0.1)}
            className="p-1.5 text-muted-foreground hover:text-foreground"
          >
            <ZoomOut className="h-3.5 w-3.5" />
          </button>
          <span className="w-11 text-center font-mono text-[11px]">{Math.round(zoom * 100)}%</span>
          <button
            type="button"
            aria-label="Zoom in"
            onClick={() => setZoom(zoom + 0.1)}
            className="p-1.5 text-muted-foreground hover:text-foreground"
          >
            <ZoomIn className="h-3.5 w-3.5" />
          </button>
        </div>

        <Button
          type="button"
          size="sm"
          disabled={exporting}
          onClick={() => void handleDownloadPdf()}
          className="h-8 gap-1.5 px-3 text-xs"
        >
          {exporting ? (
            <Loader2 className="h-3.5 w-3.5 animate-spin" />
          ) : (
            <Download className="h-3.5 w-3.5" />
          )}
          Download PDF
        </Button>

        <button
          type="button"
          onClick={toggleTheme}
          aria-label="Toggle theme"
          className="flex h-8 w-8 items-center justify-center rounded-lg border border-border bg-background text-muted-foreground hover:text-foreground"
        >
          {theme === "dark" ? <Sun className="h-3.5 w-3.5" /> : <Moon className="h-3.5 w-3.5" />}
        </button>

        <Link
          href="/billing"
          title="Subscription & Billing"
          className="flex h-8 w-8 items-center justify-center rounded-lg border border-border bg-background text-muted-foreground hover:border-orange-500/50 hover:text-orange-500"
        >
          <CreditCard className="h-3.5 w-3.5" />
        </Link>

        <Link
          href="/dashboard"
          title="Dashboard & Profile"
          className="flex h-8 w-8 items-center justify-center rounded-lg border border-border bg-background text-muted-foreground hover:border-orange-500/50 hover:text-foreground"
        >
          <UserIcon className="h-3.5 w-3.5" />
        </Link>
      </div>
    </header>
  );
}
