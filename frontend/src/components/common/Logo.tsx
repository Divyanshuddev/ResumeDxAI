import Link from "next/link";
import { FileText, Sparkles } from "lucide-react";
import { cn } from "@/lib/utils";

export function BrandLogo({
  href = "/",
  compact = false,
  className,
}: {
  href?: string;
  compact?: boolean;
  className?: string;
}) {
  return (
    <Link href={href} className={cn("inline-flex items-center gap-2.5 group", className)}>
      <span className="relative flex h-9 w-9 shrink-0 items-center justify-center rounded-lg border border-orange-500/40 bg-orange-500/15 text-orange-500 shadow-sm transition-transform group-hover:scale-105">
        <FileText className="h-4.5 w-4.5" />
        <Sparkles className="absolute -right-1 -top-1 h-3 w-3 text-orange-400" />
      </span>
      <span className="flex flex-col leading-none">
        <span className="text-lg font-bold tracking-tight">
          <span className="text-foreground">Resume</span>
          <span className="text-orange-500">DxAI</span>
        </span>
        {!compact && (
          <span className="mt-0.5 font-mono text-[9px] uppercase tracking-[0.18em] text-muted-foreground">
            AI-POWERED RESUME BUILDER
          </span>
        )}
      </span>
    </Link>
  );
}
