import Link from "next/link";
import {
  ArrowRight,
  CheckCircle2,
  Cloud,
  Cpu,
  Download,
  FileText,
  Layers,
  ShieldCheck,
  Sparkles,
  Target,
  TrendingUp,
  Wand2,
} from "lucide-react";
import { Navbar } from "@/components/common/Navbar";

const FEATURES = [
  {
    icon: Wand2,
    title: "AI Suggestions",
    desc: "Get real-time, role-based bullet improvements without inventing fake metrics.",
  },
  {
    icon: Layers,
    title: "5 Professional Templates",
    desc: "Switch cleanly between Modern, Corporate, Executive, Technical, and Creative.",
  },
  {
    icon: Target,
    title: "ATS Optimization",
    desc: "Compare against any job description and identify missing or weak keywords.",
  },
  {
    icon: Download,
    title: "Export Anytime",
    desc: "Download selectable-text A4 PDFs built with the exact preview typography.",
  },
  {
    icon: TrendingUp,
    title: "Version History",
    desc: "Every AI edit is reversible with instant undo, redo, and named checkpoints.",
  },
  {
    icon: Cloud,
    title: "Cloud Save & Parse",
    desc: "Import existing PDF or DOCX resumes and manage versions securely in PostgreSQL.",
  },
];

const STEPS = [
  { num: "1", title: "Start via AI Chat or Upload" },
  { num: "2", title: "Choose a Template" },
  { num: "3", title: "Refine via Natural Language" },
  { num: "4", title: "Download A4 PDF & Apply" },
];

export default function HomePage() {
  return (
    <div className="bg-tech-grid relative min-h-screen overflow-hidden bg-background">
      {/* Subtle corner warm ambient accent matching reference images */}
      <div
        aria-hidden="true"
        className="pointer-events-none fixed -left-40 -top-40 h-96 w-96 rounded-full bg-orange-500/15 blur-3xl"
      />
      <div
        aria-hidden="true"
        className="pointer-events-none fixed -bottom-40 -right-40 h-96 w-96 rounded-full bg-orange-500/10 blur-3xl"
      />

      <Navbar />

      <main className="relative mx-auto max-w-7xl px-4 pb-20 pt-10 sm:px-6 lg:pt-16">
        {/* HERO SECTION (Inspired by Reference Images 2 & 6) */}
        <section className="grid items-center gap-12 lg:grid-cols-[1.05fr_0.95fr]">
          <div>
            <div className="inline-flex items-center gap-2 rounded-full border border-orange-500/40 bg-orange-500/10 px-3.5 py-1 font-mono text-xs text-orange-500">
              <Sparkles className="h-3.5 w-3.5" />
              AI Resume Builder
            </div>

            <h1 className="mt-5 text-4xl font-bold tracking-tight text-foreground sm:text-5xl lg:text-[3.4rem] lg:leading-[1.08]">
              Create ATS-Ready Resumes{" "}
              <span className="text-orange-500">with AI</span>
            </h1>

            <p className="mt-4 font-mono text-sm font-semibold text-orange-500">
              &ldquo;Your Resume. Your Vision. AI-Powered.&rdquo;
            </p>
            <p className="mt-3 max-w-xl text-base leading-relaxed text-muted-foreground">
              Build, format, customize, and tailor your resume through natural conversation.
              No complex layout menus—just describe what you want and watch your live A4
              document update in real time.
            </p>

            <div className="mt-7 flex flex-wrap items-center gap-3.5">
              <Link
                href="/register"
                className="inline-flex h-11 items-center gap-2 rounded-lg bg-orange-500 px-6 font-mono text-sm font-semibold text-white shadow-sm transition-colors hover:bg-orange-600"
              >
                Build My Resume
                <ArrowRight className="h-4 w-4" />
              </Link>
              <Link
                href="/pricing"
                className="inline-flex h-11 items-center gap-2 rounded-lg border border-border bg-card px-5 font-mono text-sm font-medium text-foreground transition-colors hover:border-orange-500/60"
              >
                3 Days Free · ₹29/mo
              </Link>
            </div>

            {/* 3 Hero Mini Pillars */}
            <div className="mt-9 grid max-w-lg grid-cols-3 divide-x divide-border border-t border-border/70 pt-6">
              <div className="pr-3">
                <FileText className="h-4 w-4 text-orange-500" />
                <div className="mt-2 font-mono text-xs font-medium text-foreground">
                  AI-Powered Writing
                </div>
              </div>
              <div className="px-3">
                <Layers className="h-4 w-4 text-orange-500" />
                <div className="mt-2 font-mono text-xs font-medium text-foreground">
                  5 Clean Templates
                </div>
              </div>
              <div className="pl-3">
                <Cpu className="h-4 w-4 text-orange-500" />
                <div className="mt-2 font-mono text-xs font-medium text-foreground">
                  Auto Align via Chat
                </div>
              </div>
            </div>
          </div>

          {/* Interactive Workspace Showcase Mockup matching Reference Image 2/6 */}
          <div className="relative">
            <div className="mx-auto mb-3 flex w-fit items-center gap-2 rounded-full border border-orange-500/40 bg-card px-3.5 py-1 font-mono text-xs text-foreground shadow-sm">
              <CheckCircle2 className="h-3.5 w-3.5 text-orange-500" />
              ATS Ready · Live React Preview
            </div>

            <div className="orange-glow-border relative rounded-2xl border border-orange-500/40 bg-card p-3 shadow-2xl">
              {/* macOS Window Chrome */}
              <div className="mb-3 flex items-center justify-between border-b border-border pb-2.5">
                <div className="flex items-center gap-1.5">
                  <span className="h-2.5 w-2.5 rounded-full bg-rose-500" />
                  <span className="h-2.5 w-2.5 rounded-full bg-amber-400" />
                  <span className="h-2.5 w-2.5 rounded-full bg-emerald-500" />
                </div>
                <span className="font-mono text-[10px] text-muted-foreground">
                  resumedxai / workspace
                </span>
                <span className="rounded border border-orange-500/40 bg-orange-500/15 px-1.5 py-0.5 font-mono text-[10px] font-bold text-orange-500">
                  AI
                </span>
              </div>

              <div className="grid gap-3 sm:grid-cols-[1.1fr_1fr]">
                {/* Mock Left AI Chat */}
                <div className="flex flex-col justify-between rounded-xl border border-border bg-background/80 p-3">
                  <div className="space-y-2.5">
                    <div className="flex items-center gap-1.5 font-mono text-[11px] font-semibold text-orange-500">
                      <Sparkles className="h-3.5 w-3.5" />
                      AI Assistant
                    </div>
                    <div className="rounded-lg bg-orange-500 px-2.5 py-2 text-[11px] text-white">
                      Switch to a two-column layout and highlight Python &amp; FastAPI.
                    </div>
                    <div className="rounded-lg border border-border bg-card p-2.5 text-[11px] text-muted-foreground">
                      <div className="font-medium text-foreground">Applied structured edit:</div>
                      <ul className="mt-1 space-y-0.5 text-[10px]">
                        <li className="flex items-center gap-1">
                          <CheckCircle2 className="h-3 w-3 text-emerald-500" />
                          Layout: 2-Column Clean
                        </li>
                        <li className="flex items-center gap-1">
                          <CheckCircle2 className="h-3 w-3 text-emerald-500" />
                          ATS Skills Section Updated
                        </li>
                      </ul>
                    </div>
                  </div>
                  <div className="mt-3 flex items-center justify-between rounded-lg border border-border bg-card px-2.5 py-1.5 font-mono text-[10px] text-muted-foreground">
                    <span>Ask AI to refine design...</span>
                    <span className="rounded bg-orange-500 px-1.5 py-0.5 text-white">→</span>
                  </div>
                </div>

                {/* Mock Right White A4 Resume Card */}
                <div className="rounded-xl bg-white p-4 text-slate-900 shadow-lg">
                  <div className="border-b-2 border-orange-500 pb-2">
                    <div className="text-sm font-bold text-slate-900">Alex Johnson</div>
                    <div className="text-[10px] font-semibold text-orange-600">
                      Full Stack AI Engineer
                    </div>
                  </div>
                  <div className="mt-2.5 space-y-2 text-[9px] text-slate-700">
                    <div>
                      <div className="font-bold uppercase tracking-wider text-slate-900">
                        Experience
                      </div>
                      <div className="mt-0.5 h-1.5 w-full rounded bg-slate-200" />
                      <div className="mt-1 h-1.5 w-5/6 rounded bg-slate-200" />
                    </div>
                    <div>
                      <div className="font-bold uppercase tracking-wider text-slate-900">
                        Projects
                      </div>
                      <div className="mt-0.5 h-1.5 w-11/12 rounded bg-slate-200" />
                      <div className="mt-1 h-1.5 w-3/4 rounded bg-slate-200" />
                    </div>
                    <div>
                      <div className="font-bold uppercase tracking-wider text-slate-900">
                        Skills
                      </div>
                      <div className="mt-1 flex flex-wrap gap-1">
                        <span className="rounded bg-slate-100 px-1.5 py-0.5 font-mono text-[8px]">
                          Python
                        </span>
                        <span className="rounded bg-slate-100 px-1.5 py-0.5 font-mono text-[8px]">
                          FastAPI
                        </span>
                        <span className="rounded bg-slate-100 px-1.5 py-0.5 font-mono text-[8px]">
                          Next.js
                        </span>
                      </div>
                    </div>
                  </div>
                </div>
              </div>
            </div>

            <div className="mx-auto mt-3 flex w-fit items-center gap-2 rounded-full border border-orange-500/40 bg-card px-3.5 py-1 font-mono text-xs text-foreground shadow-sm">
              <Sparkles className="h-3.5 w-3.5 text-orange-500" />
              AI Formatting &amp; Alignment
            </div>
          </div>
        </section>

        {/* Bottom Dock Highlight Bar */}
        <section className="mt-14 rounded-2xl border border-orange-500/30 bg-card/90 p-5 shadow-lg">
          <div className="grid gap-6 sm:grid-cols-2 lg:grid-cols-4">
            <div className="flex items-start gap-3">
              <Sparkles className="mt-0.5 h-5 w-5 shrink-0 text-orange-500" />
              <div>
                <div className="font-mono text-xs font-bold text-foreground">All-in-One Solution</div>
                <div className="mt-0.5 text-xs text-muted-foreground">
                  Chat-first editing, upload parsing, and ATS tailoring in one workspace.
                </div>
              </div>
            </div>
            <div className="flex items-start gap-3">
              <Layers className="mt-0.5 h-5 w-5 shrink-0 text-orange-500" />
              <div>
                <div className="font-mono text-xs font-bold text-foreground">5 Switchable Templates</div>
                <div className="mt-0.5 text-xs text-muted-foreground">
                  Change templates anytime without losing a single line of data.
                </div>
              </div>
            </div>
            <div className="flex items-start gap-3">
              <ShieldCheck className="mt-0.5 h-5 w-5 shrink-0 text-orange-500" />
              <div>
                <div className="font-mono text-xs font-bold text-foreground">Zero Fabrication</div>
                <div className="mt-0.5 text-xs text-muted-foreground">
                  AI asks for missing details and never invents fake credentials.
                </div>
              </div>
            </div>
            <div className="flex items-start gap-3">
              <Download className="mt-0.5 h-5 w-5 shrink-0 text-orange-500" />
              <div>
                <div className="font-mono text-xs font-bold text-foreground">Selectable A4 PDF</div>
                <div className="mt-0.5 text-xs text-muted-foreground">
                  Export crisp multi-page PDFs matching your live preview pixel-for-pixel.
                </div>
              </div>
            </div>
          </div>
        </section>

        {/* FEATURES SECTION (Inspired by Reference Image 4) */}
        <section id="features" className="mt-24">
          <div className="text-center">
            <div className="inline-flex items-center gap-1.5 rounded-full border border-border bg-card px-3 py-1 font-mono text-xs text-orange-500">
              <Sparkles className="h-3 w-3" />
              Features
            </div>
            <h2 className="mt-4 text-3xl font-bold tracking-tight sm:text-4xl">
              Everything You Need to Build a{" "}
              <span className="text-orange-500">Standout Resume</span>
            </h2>
            <p className="mx-auto mt-2.5 max-w-2xl font-mono text-xs text-muted-foreground sm:text-sm">
              Powerful AI structured operations, five ATS-safe templates, version history, and job matching—all in one place.
            </p>
          </div>

          <div className="mt-12 grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
            {FEATURES.map((feat) => {
              const Icon = feat.icon;
              return (
                <div
                  key={feat.title}
                  className="rounded-2xl border border-border bg-card p-6 transition-colors hover:border-orange-500/50"
                >
                  <div className="flex h-10 w-10 items-center justify-center rounded-xl border border-orange-500/30 bg-orange-500/10 text-orange-500">
                    <Icon className="h-5 w-5" />
                  </div>
                  <h3 className="mt-4 text-base font-bold text-foreground">{feat.title}</h3>
                  <p className="mt-1.5 text-xs leading-relaxed text-muted-foreground">{feat.desc}</p>
                </div>
              );
            })}
          </div>

          {/* How It Works Horizontal Stepper Bar */}
          <div className="mt-10 rounded-2xl border border-orange-500/30 bg-card/90 px-6 py-4">
            <div className="flex flex-col items-start justify-between gap-4 lg:flex-row lg:items-center">
              <span className="font-mono text-xs font-bold uppercase tracking-wider text-orange-500">
                How It Works?
              </span>
              <div className="grid w-full flex-1 gap-3 sm:grid-cols-2 lg:grid-cols-4">
                {STEPS.map((s) => (
                  <div key={s.num} className="flex items-center gap-2 font-mono text-xs">
                    <span className="flex h-6 w-6 shrink-0 items-center justify-center rounded border border-orange-500/40 bg-orange-500/15 font-bold text-orange-500">
                      {s.num}
                    </span>
                    <span className="text-foreground">{s.title}</span>
                  </div>
                ))}
              </div>
            </div>
          </div>
        </section>
      </main>
    </div>
  );
}
