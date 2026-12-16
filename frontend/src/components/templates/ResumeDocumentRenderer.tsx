"use client";

import React, { memo } from "react";
import type { ResumeData, SectionKey } from "@/types/resume";
import { cn } from "@/lib/utils";

const FONT_CSS: Record<string, string> = {
  Inter: "'Space Grotesk', 'Inter', system-ui, sans-serif",
  Georgia: "Georgia, 'Times New Roman', serif",
  Merriweather: "Georgia, serif",
  "JetBrains Mono": "var(--font-mono), 'JetBrains Mono', monospace",
  "Plus Jakarta Sans": "'Space Grotesk', system-ui, sans-serif",
};

const SIDEBAR_SECTIONS = new Set<SectionKey>([
  "skills",
  "education",
  "certifications",
  "languages",
  "achievements",
]);

const SECTION_LABELS: Record<SectionKey, string> = {
  summary: "Professional Summary",
  experience: "Experience",
  skills: "Skills",
  projects: "Projects",
  education: "Education",
  certifications: "Certifications",
  achievements: "Achievements",
  languages: "Languages",
};

interface Props {
  data: ResumeData;
  selectedSection: SectionKey | null;
  onSelectSection?: (section: SectionKey) => void;
}

function renderBulletList(bullets: string[], bulletStyle: string) {
  const clean = bullets.filter((b) => b.trim().length > 0);
  if (!clean.length) return null;
  const listClass =
    bulletStyle === "square"
      ? "list-[square]"
      : bulletStyle === "disc"
        ? "list-disc"
        : "list-none";

  return (
    <ul className={cn("mt-1 space-y-0.5 text-slate-800", listClass, listClass !== "list-none" && "pl-4")}>
      {clean.map((b, idx) => (
        <li key={idx}>{bulletStyle === "dash" ? `– ${b}` : b}</li>
      ))}
    </ul>
  );
}

const SectionBlock = memo(function SectionBlock({
  section,
  data,
  isSelected,
  onSelect,
}: {
  section: SectionKey;
  data: ResumeData;
  isSelected: boolean;
  onSelect?: (section: SectionKey) => void;
}) {
  const { layout } = data;
  const headingStyle: React.CSSProperties = {
    fontSize: `${layout.headingSize}pt`,
    color: layout.primaryColor,
    marginBottom: `${layout.paragraphSpacing}pt`,
    borderColor: layout.primaryColor,
  };

  let body: React.ReactNode = null;

  if (section === "summary" && data.summary.trim()) {
    body = <p className="text-slate-800 whitespace-pre-line">{data.summary}</p>;
  } else if (section === "experience" && data.experience.length > 0) {
    body = (
      <div style={{ display: "flex", flexDirection: "column", gap: `${layout.paragraphSpacing + 2}pt` }}>
        {data.experience.map((exp) => (
          <div key={exp.id} className="break-inside-avoid">
            <div className="flex items-baseline justify-between gap-2">
              <div>
                <div className="font-bold text-slate-900">{exp.role}</div>
                <div className="text-slate-600" style={{ fontSize: `${Math.max(8, layout.fontSize - 0.5)}pt` }}>
                  {[exp.company, exp.location].filter(Boolean).join(" · ")}
                </div>
              </div>
              <div
                className="shrink-0 text-slate-600"
                style={{ fontSize: `${Math.max(8, layout.fontSize - 0.5)}pt` }}
              >
                {[exp.startDate, exp.current ? "Present" : exp.endDate].filter(Boolean).join(" – ")}
              </div>
            </div>
            {renderBulletList(exp.bullets, layout.bulletStyle)}
          </div>
        ))}
      </div>
    );
  } else if (section === "projects" && data.projects.length > 0) {
    body = (
      <div style={{ display: "flex", flexDirection: "column", gap: `${layout.paragraphSpacing + 2}pt` }}>
        {data.projects.map((proj) => (
          <div key={proj.id} className="break-inside-avoid">
            <div className="flex items-baseline justify-between gap-2">
              <div>
                <div className="font-bold text-slate-900">
                  {proj.name}
                  {proj.role ? ` — ${proj.role}` : ""}
                </div>
                {proj.technologies.length > 0 && (
                  <div className="text-slate-600" style={{ fontSize: `${Math.max(8, layout.fontSize - 0.5)}pt` }}>
                    {proj.technologies.join(", ")}
                  </div>
                )}
              </div>
              {proj.url && (
                <div className="shrink-0 text-slate-600" style={{ fontSize: `${Math.max(8, layout.fontSize - 0.5)}pt` }}>
                  {proj.url}
                </div>
              )}
            </div>
            {proj.description && <p className="mt-0.5 text-slate-800">{proj.description}</p>}
            {renderBulletList(proj.bullets, layout.bulletStyle)}
          </div>
        ))}
      </div>
    );
  } else if (section === "skills" && data.skills.length > 0) {
    body =
      layout.template === "technical" ? (
        <div className="flex flex-wrap gap-1.5">
          {data.skills.map((skill) => (
            <span
              key={skill}
              className="rounded border border-slate-300 bg-slate-100 px-2 py-0.5 text-slate-900"
              style={{ fontSize: `${Math.max(7.5, layout.fontSize - 1)}pt` }}
            >
              {skill}
            </span>
          ))}
        </div>
      ) : (
        <p className="text-slate-800">{data.skills.join(", ")}</p>
      );
  } else if (section === "education" && data.education.length > 0) {
    body = (
      <div style={{ display: "flex", flexDirection: "column", gap: `${layout.paragraphSpacing}pt` }}>
        {data.education.map((edu) => (
          <div key={edu.id} className="flex items-baseline justify-between gap-2">
            <div>
              <div className="font-bold text-slate-900">
                {edu.degree}
                {edu.fieldOfStudy ? ` in ${edu.fieldOfStudy}` : ""}
              </div>
              <div className="text-slate-600" style={{ fontSize: `${Math.max(8, layout.fontSize - 0.5)}pt` }}>
                {edu.institution}
                {edu.gpa ? ` · GPA: ${edu.gpa}` : ""}
              </div>
            </div>
            <div className="shrink-0 text-slate-600" style={{ fontSize: `${Math.max(8, layout.fontSize - 0.5)}pt` }}>
              {[edu.startDate, edu.endDate].filter(Boolean).join(" – ")}
            </div>
          </div>
        ))}
      </div>
    );
  } else if (section === "certifications" && data.certifications.length > 0) {
    body = (
      <div className="space-y-1">
        {data.certifications.map((cert) => (
          <div key={cert.id} className="text-slate-800">
            <span className="font-semibold text-slate-900">{cert.name}</span>
            {cert.issuer ? ` — ${cert.issuer}` : ""}
            {cert.date ? ` (${cert.date})` : ""}
          </div>
        ))}
      </div>
    );
  } else if (section === "achievements" && data.achievements.length > 0) {
    body = renderBulletList(data.achievements, layout.bulletStyle);
  } else if (section === "languages" && data.languages.length > 0) {
    body = <p className="text-slate-800">{data.languages.join(", ")}</p>;
  }

  if (!body) return null;

  return (
    <section
      role="button"
      tabIndex={0}
      onClick={(e) => {
        e.stopPropagation();
        onSelect?.(section);
      }}
      onKeyDown={(e) => {
        if (e.key === "Enter" || e.key === " ") {
          e.preventDefault();
          onSelect?.(section);
        }
      }}
      style={{ marginBottom: `${layout.sectionSpacing}pt` }}
      className={cn(
        "group relative rounded transition-all cursor-pointer",
        isSelected
          ? "ring-2 ring-orange-500 ring-offset-2 ring-offset-white bg-orange-50/40"
          : "hover:ring-1 hover:ring-orange-400/70 hover:ring-offset-2 hover:ring-offset-white"
      )}
    >
      <span
        className={cn(
          "pointer-events-none absolute -top-2.5 right-1 rounded px-1.5 py-0.5 font-mono text-[9px] font-semibold uppercase tracking-wider transition-opacity",
          isSelected
            ? "bg-orange-500 text-white opacity-100"
            : "bg-slate-800 text-white opacity-0 group-hover:opacity-100"
        )}
      >
        {SECTION_LABELS[section]}
      </span>
      <h2
        style={headingStyle}
        className={cn(
          "font-bold leading-snug",
          layout.headingStyle === "uppercase" && "uppercase tracking-wider border-b border-slate-300 pb-0.5",
          layout.headingStyle === "underline" && "border-b-2 pb-0.5",
          layout.headingStyle === "accent-bar" && "border-l-4 pl-2"
        )}
      >
        {SECTION_LABELS[section]}
      </h2>
      {body}
    </section>
  );
});

export const ResumeDocumentRenderer = memo(function ResumeDocumentRenderer({
  data,
  selectedSection,
  onSelectSection,
}: Props) {
  const { personalInfo, layout, sectionOrder } = data;
  const contactItems = [
    personalInfo.email,
    personalInfo.phone,
    personalInfo.location,
    personalInfo.linkedin,
    personalInfo.portfolio,
  ].filter((v) => v && v.trim().length > 0);

  const isExecutive = layout.template === "executive";
  const isCorporate = layout.template === "corporate";
  const isTwoCol = layout.columns === 2;

  const hasAnyContent =
    Boolean(data.summary.trim()) ||
    data.experience.length > 0 ||
    data.skills.length > 0 ||
    data.projects.length > 0 ||
    data.education.length > 0 ||
    data.certifications.length > 0 ||
    data.achievements.length > 0 ||
    data.languages.length > 0;

  return (
    <div
      style={{
        fontFamily: FONT_CSS[layout.fontFamily] || FONT_CSS.Inter,
        fontSize: `${layout.fontSize}pt`,
        lineHeight: layout.lineSpacing,
        padding: `${layout.margin}mm`,
      }}
      className="min-h-[297mm] w-[210mm] bg-white text-slate-900 shadow-2xl"
    >
      {/* Header */}
      <header
        style={{
          marginBottom: `${layout.sectionSpacing + 2}pt`,
          textAlign: layout.alignment,
          borderColor: layout.primaryColor,
          backgroundColor: isExecutive ? layout.primaryColor : undefined,
        }}
        className={cn(
          "pb-2.5",
          isExecutive
            ? "rounded-md p-4 text-white"
            : isCorporate
              ? "border-b-[3px] border-double"
              : "border-b-2"
        )}
      >
        <h1
          style={{ fontSize: `${layout.nameSize}pt` }}
          className="font-bold leading-tight tracking-tight"
        >
          {personalInfo.fullName || "Your Name"}
        </h1>
        {personalInfo.jobTitle && (
          <div
            style={{
              fontSize: `${layout.fontSize + 2}pt`,
              color: isExecutive ? "rgba(255,255,255,0.9)" : layout.primaryColor,
            }}
            className="mt-1 font-semibold"
          >
            {personalInfo.jobTitle}
          </div>
        )}
        {contactItems.length > 0 && (
          <div
            style={{ fontSize: `${Math.max(8, layout.fontSize - 1)}pt` }}
            className={cn(
              "mt-1.5 flex flex-wrap gap-x-2 gap-y-0.5",
              layout.alignment === "center" && "justify-center",
              layout.alignment === "right" && "justify-end",
              isExecutive ? "text-white/85" : "text-slate-600"
            )}
          >
            {contactItems.map((item, idx) => (
              <React.Fragment key={item}>
                {idx > 0 && <span className="opacity-50">•</span>}
                <span>{item}</span>
              </React.Fragment>
            ))}
          </div>
        )}
      </header>

      {/* Empty prompt guidance inside starter document */}
      {!hasAnyContent && (
        <div className="mt-8 rounded-lg border border-dashed border-slate-300 bg-slate-50 p-6 text-center text-slate-500">
          <p className="font-semibold text-slate-700">Your live resume preview is ready.</p>
          <p className="mt-1 text-xs">
            Describe your role, experience, skills, or upload an existing PDF/DOCX in the AI Assistant panel on the left.
          </p>
        </div>
      )}

      {/* 1-Column or 2-Column Body */}
      {isTwoCol ? (
        <div className="grid grid-cols-[34%_1fr] items-start gap-4">
          <aside
            style={{ borderLeftColor: layout.primaryColor }}
            className="rounded border-l-[3px] bg-slate-50 p-3"
          >
            {sectionOrder
              .filter((sec) => SIDEBAR_SECTIONS.has(sec))
              .map((sec) => (
                <SectionBlock
                  key={sec}
                  section={sec}
                  data={data}
                  isSelected={selectedSection === sec}
                  onSelect={onSelectSection}
                />
              ))}
          </aside>
          <div className="min-w-0">
            {sectionOrder
              .filter((sec) => !SIDEBAR_SECTIONS.has(sec))
              .map((sec) => (
                <SectionBlock
                  key={sec}
                  section={sec}
                  data={data}
                  isSelected={selectedSection === sec}
                  onSelect={onSelectSection}
                />
              ))}
          </div>
        </div>
      ) : (
        <div>
          {sectionOrder.map((sec) => (
            <SectionBlock
              key={sec}
              section={sec}
              data={data}
              isSelected={selectedSection === sec}
              onSelect={onSelectSection}
            />
          ))}
        </div>
      )}
    </div>
  );
});
