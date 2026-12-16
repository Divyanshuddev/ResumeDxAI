"use client";

import React, { useEffect, useRef } from "react";
import { ChevronLeft, ChevronRight, Layers, X } from "lucide-react";
import { ResumeDocumentRenderer } from "@/components/templates/ResumeDocumentRenderer";
import { useResumeStore } from "@/stores/useResumeStore";

const A4_WIDTH_PX = 794; // 210mm @ 96dpi
const A4_HEIGHT_PX = 1123; // 297mm @ 96dpi

export function ResumePreviewPanel() {
  const resume = useResumeStore((s) => s.resume);
  const zoom = useResumeStore((s) => s.zoom);
  const zoomMode = useResumeStore((s) => s.zoomMode);
  const setZoom = useResumeStore((s) => s.setZoom);
  const activePage = useResumeStore((s) => s.activePage);
  const totalPages = useResumeStore((s) => s.totalPages);
  const selectedSection = useResumeStore((s) => s.selectedSection);
  const setSelectedSection = useResumeStore((s) => s.setSelectedSection);
  const setPageInfo = useResumeStore((s) => s.setPageInfo);

  const docMeasureRef = useRef<HTMLDivElement | null>(null);
  const scrollContainerRef = useRef<HTMLDivElement | null>(null);

  useEffect(() => {
    const container = scrollContainerRef.current;
    if (!container || zoomMode !== "fit") return;
    const fitToWidth = () => {
      const availableWidth = container.clientWidth - 48;
      if (availableWidth > 120) {
        const fitted = Math.min(1.0, Math.max(0.4, Number((availableWidth / A4_WIDTH_PX).toFixed(2))));
        setZoom(fitted, "fit");
      }
    };
    fitToWidth();
    const observer = new ResizeObserver(fitToWidth);
    observer.observe(container);
    return () => observer.disconnect();
  }, [zoomMode, setZoom]);

  useEffect(() => {
    const el = docMeasureRef.current;
    if (!el) return;
    const updatePages = () => {
      const height = el.scrollHeight || A4_HEIGHT_PX;
      const pages = Math.max(1, Math.ceil((height - 8) / A4_HEIGHT_PX));
      const nextActive = Math.min(activePage, pages);
      if (nextActive !== activePage || pages !== totalPages) {
        setPageInfo(nextActive, pages);
      }
    };
    updatePages();
    const observer = new ResizeObserver(updatePages);
    observer.observe(el);
    return () => observer.disconnect();
  }, [resume?.data, activePage, totalPages, setPageInfo]);

  const jumpToPage = (pageNum: number) => {
    const clamped = Math.max(1, Math.min(totalPages, pageNum));
    setPageInfo(clamped, totalPages);
    if (scrollContainerRef.current) {
      scrollContainerRef.current.scrollTo({
        top: (clamped - 1) * A4_HEIGHT_PX * zoom,
        behavior: "smooth",
      });
    }
  };

  if (!resume) {
    return (
      <div className="flex h-full items-center justify-center p-8 text-sm text-muted-foreground">
        Loading live resume preview...
      </div>
    );
  }

  return (
    <div className="flex h-full flex-col bg-muted/30">
      {/* Preview Sub-toolbar: Page Navigation + Active Section Context */}
      <div className="flex flex-wrap items-center justify-between gap-2 border-b border-border bg-card/80 px-4 py-2 text-xs">
        <div className="flex items-center gap-2 text-muted-foreground">
          <Layers className="h-3.5 w-3.5 text-orange-500" />
          <span className="font-mono uppercase tracking-wider text-[11px]">
            A4 Live Preview ({Math.round(zoom * 100)}%)
          </span>
          {selectedSection && (
            <span className="inline-flex items-center gap-1 rounded-full border border-orange-500/40 bg-orange-500/15 px-2.5 py-0.5 font-mono text-[11px] text-orange-500">
              Selected: {selectedSection}
              <button
                type="button"
                aria-label="Clear section selection"
                onClick={() => setSelectedSection(null)}
                className="ml-0.5 hover:text-foreground"
              >
                <X className="h-3 w-3" />
              </button>
            </span>
          )}
        </div>

        <div className="flex items-center gap-1.5 font-mono">
          <button
            type="button"
            onClick={() => setZoom(zoom, "fit")}
            className={`rounded border px-2 py-1 text-[11px] transition-colors ${
              zoomMode === "fit"
                ? "border-orange-500/60 bg-orange-500/15 text-orange-500"
                : "border-border bg-background text-muted-foreground hover:text-foreground"
            }`}
          >
            Fit
          </button>
          <button
            type="button"
            disabled={activePage <= 1}
            onClick={() => jumpToPage(activePage - 1)}
            aria-label="Previous page"
            className="rounded border border-border bg-background p-1 text-muted-foreground hover:text-foreground disabled:opacity-40"
          >
            <ChevronLeft className="h-3.5 w-3.5" />
          </button>
          <span className="px-1.5 text-[11px] text-muted-foreground">
            Page {activePage} / {totalPages}
          </span>
          <button
            type="button"
            disabled={activePage >= totalPages}
            onClick={() => jumpToPage(activePage + 1)}
            aria-label="Next page"
            className="rounded border border-border bg-background p-1 text-muted-foreground hover:text-foreground disabled:opacity-40"
          >
            <ChevronRight className="h-3.5 w-3.5" />
          </button>
        </div>
      </div>

      {/* Scrollable A4 Document Stage */}
      <div
        ref={scrollContainerRef}
        onClick={() => setSelectedSection(null)}
        className="slim-scroll flex-1 overflow-auto p-4 sm:p-8"
      >
        <div
          className="mx-auto transition-transform duration-150"
          style={{
            width: `${A4_WIDTH_PX * zoom}px`,
            minHeight: `${A4_HEIGHT_PX * zoom}px`,
          }}
        >
          <div
            ref={docMeasureRef}
            style={{
              width: `${A4_WIDTH_PX}px`,
              transform: `scale(${zoom})`,
              transformOrigin: "top left",
            }}
            className="relative"
          >
            <ResumeDocumentRenderer
              data={resume.data}
              selectedSection={selectedSection}
              onSelectSection={setSelectedSection}
            />

            {/* Visual A4 page break markers for multi-page documents */}
            {Array.from({ length: Math.max(0, totalPages - 1) }).map((_, idx) => (
              <div
                key={idx}
                style={{ top: `${(idx + 1) * A4_HEIGHT_PX}px` }}
                className="pointer-events-none absolute inset-x-0 flex items-center justify-center border-t-2 border-dashed border-orange-500/50"
              >
                <span className="-mt-3 rounded bg-orange-500 px-2 py-0.5 font-mono text-[10px] font-semibold text-white shadow">
                  Page {idx + 2} Break
                </span>
              </div>
            ))}
          </div>
        </div>
      </div>
    </div>
  );
}
