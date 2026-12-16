"use client";

import React, { useEffect, useState } from "react";
import { BookmarkPlus, History, Loader2, RotateCcw, Sparkles, X } from "lucide-react";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { formatDateTime } from "@/lib/utils";
import { resumesApi } from "@/services/api";
import { useResumeStore } from "@/stores/useResumeStore";
import type { ResumeVersionOut } from "@/types/resume";

interface Props {
  resumeId: string;
  open: boolean;
  onClose: () => void;
}

export function VersionHistoryDrawer({ resumeId, open, onClose }: Props) {
  const [versions, setVersions] = useState<ResumeVersionOut[]>([]);
  const [loading, setLoading] = useState(false);
  const [checkpointLabel, setCheckpointLabel] = useState("");
  const [restoring, setRestoring] = useState<number | null>(null);

  const resume = useResumeStore((s) => s.resume);
  const setResume = useResumeStore((s) => s.setResume);

  const load = async () => {
    setLoading(true);
    try {
      const list = await resumesApi.versions(resumeId);
      setVersions(list);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    if (open) {
      void load();
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [open, resumeId, resume?.current_version_number]);

  if (!open) return null;

  const handleSaveCheckpoint = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!checkpointLabel.trim()) return;
    await resumesApi.checkpoint(resumeId, checkpointLabel.trim());
    setCheckpointLabel("");
    await load();
  };

  const handleRestore = async (versionNum: number) => {
    setRestoring(versionNum);
    try {
      const updated = await resumesApi.restoreVersion(resumeId, versionNum);
      setResume(updated);
      await load();
    } finally {
      setRestoring(null);
    }
  };

  return (
    <div className="fixed inset-0 z-50 flex justify-end bg-black/60 backdrop-blur-sm">
      <div className="flex h-full w-full max-w-md flex-col border-l border-border bg-card shadow-2xl">
        <div className="flex items-center justify-between border-b border-border px-5 py-4">
          <div className="flex items-center gap-2">
            <History className="h-4 w-4 text-orange-500" />
            <h2 className="text-sm font-bold">Version History & Checkpoints</h2>
          </div>
          <button type="button" onClick={onClose} aria-label="Close version history">
            <X className="h-4 w-4 text-muted-foreground hover:text-foreground" />
          </button>
        </div>

        <form onSubmit={handleSaveCheckpoint} className="border-b border-border p-4">
          <div className="flex gap-2">
            <Input
              value={checkpointLabel}
              onChange={(e) => setCheckpointLabel(e.target.value)}
              placeholder="Checkpoint name (e.g., Before tailoring)"
              className="h-9 text-xs"
            />
            <Button type="submit" size="sm" className="h-9 shrink-0">
              <BookmarkPlus className="h-3.5 w-3.5" />
              Save
            </Button>
          </div>
        </form>

        <div className="slim-scroll flex-1 space-y-2.5 overflow-y-auto p-4">
          {loading ? (
            <div className="flex items-center gap-2 text-xs text-muted-foreground">
              <Loader2 className="h-4 w-4 animate-spin text-orange-500" />
              Loading version snapshots...
            </div>
          ) : (
            versions.map((v) => {
              const isCurrent = resume?.current_version_number === v.version_number;
              return (
                <div
                  key={v.id}
                  className="rounded-xl border border-border bg-background/60 p-3 text-xs"
                >
                  <div className="flex items-center justify-between gap-2">
                    <div className="flex items-center gap-1.5">
                      <span className="rounded bg-orange-500/15 px-1.5 py-0.5 font-mono text-[10px] font-bold text-orange-500">
                        v{v.version_number}
                      </span>
                      {v.created_by_ai && (
                        <span className="inline-flex items-center gap-0.5 rounded bg-secondary px-1.5 py-0.5 font-mono text-[10px] text-muted-foreground">
                          <Sparkles className="h-2.5 w-2.5 text-orange-500" />
                          AI
                        </span>
                      )}
                      {v.label && <span className="font-semibold text-foreground">{v.label}</span>}
                    </div>
                    {isCurrent ? (
                      <span className="font-mono text-[10px] text-emerald-500">Active</span>
                    ) : (
                      <Button
                        type="button"
                        size="sm"
                        variant="outline"
                        disabled={restoring === v.version_number}
                        onClick={() => void handleRestore(v.version_number)}
                        className="h-7 px-2 text-[11px]"
                      >
                        <RotateCcw className="h-3 w-3" />
                        Restore
                      </Button>
                    )}
                  </div>
                  <p className="mt-1.5 text-muted-foreground">{v.change_summary}</p>
                  <div className="mt-1 font-mono text-[10px] text-muted-foreground/75">
                    {formatDateTime(v.created_at)}
                  </div>
                </div>
              );
            })
          )}
        </div>
      </div>
    </div>
  );
}
