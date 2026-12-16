/** Separated Zustand store strictly for Resume Document state, Undo/Redo, and targeted autosave. */

import { create } from "zustand";
import { resumesApi } from "@/services/api";
import type { ResumeData, ResumeLayout, ResumeOut, SectionKey, TemplateId } from "@/types/resume";

export type SaveStatus = "saved" | "saving" | "unsaved" | "error";

interface ResumeStoreState {
  resume: ResumeOut | null;
  saveStatus: SaveStatus;
  saveError: string | null;
  zoom: number;
  zoomMode: "fit" | "manual";
  activePage: number;
  totalPages: number;
  selectedSection: SectionKey | null;
  localPast: ResumeData[];
  localFuture: ResumeData[];

  setResume: (resume: ResumeOut) => void;
  setZoom: (zoom: number, mode?: "fit" | "manual") => void;
  setPageInfo: (activePage: number, totalPages: number) => void;
  setSelectedSection: (section: SectionKey | null) => void;
  setTitleLocal: (title: string) => void;
  patchLayoutLocal: (patch: Partial<ResumeLayout>) => void;
  patchSectionLocal: (patch: Partial<ResumeData>) => void;
  switchTemplate: (templateId: TemplateId) => Promise<void>;
  saveTitle: (title: string) => Promise<void>;
  undo: () => Promise<void>;
  redo: () => Promise<void>;
  flushSave: (summary?: string) => Promise<void>;
}

let saveAbortController: AbortController | null = null;
let saveDebounceTimer: ReturnType<typeof setTimeout> | null = null;

export const useResumeStore = create<ResumeStoreState>((set, get) => ({
  resume: null,
  saveStatus: "saved",
  saveError: null,
  zoom: 0.78,
  zoomMode: "fit",
  activePage: 1,
  totalPages: 1,
  selectedSection: null,
  localPast: [],
  localFuture: [],

  setResume: (resume) =>
    set({
      resume,
      saveStatus: "saved",
      saveError: null,
    }),

  setZoom: (zoom, mode = "manual") =>
    set({ zoom: Math.min(1.4, Math.max(0.4, zoom)), zoomMode: mode }),

  setPageInfo: (activePage, totalPages) =>
    set({ activePage, totalPages: Math.max(1, totalPages) }),

  setSelectedSection: (selectedSection) => set({ selectedSection }),

  setTitleLocal: (title) => {
    const current = get().resume;
    if (!current) return;
    set({
      resume: { ...current, title },
      saveStatus: "unsaved",
    });
  },

  patchLayoutLocal: (patch) => {
    const current = get().resume;
    if (!current) return;
    const nextData: ResumeData = {
      ...current.data,
      layout: { ...current.data.layout, ...patch },
    };
    set((state) => ({
      localPast: [...state.localPast.slice(-19), current.data],
      localFuture: [],
      resume: {
        ...current,
        template_id: nextData.layout.template,
        data: nextData,
      },
      saveStatus: "unsaved",
    }));

    if (saveDebounceTimer) clearTimeout(saveDebounceTimer);
    saveDebounceTimer = setTimeout(() => {
      void get().flushSave("Updated layout formatting");
    }, 650);
  },

  patchSectionLocal: (patch) => {
    const current = get().resume;
    if (!current) return;
    const nextData: ResumeData = {
      ...current.data,
      ...patch,
    };
    set((state) => ({
      localPast: [...state.localPast.slice(-19), current.data],
      localFuture: [],
      resume: { ...current, data: nextData },
      saveStatus: "unsaved",
    }));

    if (saveDebounceTimer) clearTimeout(saveDebounceTimer);
    saveDebounceTimer = setTimeout(() => {
      void get().flushSave("Edited resume content");
    }, 850);
  },

  switchTemplate: async (templateId) => {
    const current = get().resume;
    if (!current) return;
    set({ saveStatus: "saving", saveError: null });
    try {
      const updated = await resumesApi.update(current.id, { template_id: templateId });
      set({ resume: updated, saveStatus: "saved" });
    } catch (err) {
      set({
        saveStatus: "error",
        saveError: err instanceof Error ? err.message : "Template switch failed",
      });
    }
  },

  saveTitle: async (title) => {
    const current = get().resume;
    if (!current || !title.trim()) return;
    set({ saveStatus: "saving", saveError: null });
    try {
      const updated = await resumesApi.update(current.id, { title: title.trim() });
      set({ resume: updated, saveStatus: "saved" });
    } catch (err) {
      set({
        saveStatus: "error",
        saveError: err instanceof Error ? err.message : "Failed to save title",
      });
    }
  },

  undo: async () => {
    const current = get().resume;
    if (!current) return;
    set({ saveStatus: "saving", saveError: null });
    try {
      const updated = await resumesApi.undo(current.id);
      set({ resume: updated, saveStatus: "saved" });
    } catch (err) {
      set({
        saveStatus: "error",
        saveError: err instanceof Error ? err.message : "Nothing to undo",
      });
    }
  },

  redo: async () => {
    const current = get().resume;
    if (!current) return;
    set({ saveStatus: "saving", saveError: null });
    try {
      const updated = await resumesApi.redo(current.id);
      set({ resume: updated, saveStatus: "saved" });
    } catch (err) {
      set({
        saveStatus: "error",
        saveError: err instanceof Error ? err.message : "Nothing to redo",
      });
    }
  },

  flushSave: async (summary) => {
    const current = get().resume;
    if (!current) return;
    if (saveAbortController) saveAbortController.abort();
    saveAbortController = new AbortController();

    set({ saveStatus: "saving", saveError: null });
    try {
      const updated = await resumesApi.update(
        current.id,
        {
          title: current.title,
          data: current.data,
          change_summary: summary || "Autosaved workspace changes",
        },
        saveAbortController.signal
      );
      set({ resume: updated, saveStatus: "saved" });
    } catch (err) {
      if (err instanceof DOMException && err.name === "AbortError") return;
      set({
        saveStatus: "error",
        saveError: err instanceof Error ? err.message : "Save failed",
      });
    }
  },
}));
