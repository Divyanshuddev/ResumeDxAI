"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import { useEffect, useState } from "react";
import { Moon, Sun } from "lucide-react";
import { BrandLogo } from "@/components/common/Logo";
import { useTheme } from "@/components/common/ThemeProvider";
import { getAuthToken } from "@/services/api";
import { cn } from "@/lib/utils";

const NAV_LINKS = [
  { href: "/", label: "Home" },
  { href: "/#features", label: "Features" },
  { href: "/pricing", label: "Pricing" },
];

export function Navbar() {
  const pathname = usePathname();
  const { theme, toggleTheme } = useTheme();
  const [hasToken, setHasToken] = useState(false);

  useEffect(() => {
    setHasToken(Boolean(getAuthToken()));
  }, [pathname]);

  return (
    <header className="sticky top-0 z-40 border-b border-border/70 bg-background/85 backdrop-blur-md">
      <div className="mx-auto flex h-16 max-w-7xl items-center justify-between px-4 sm:px-6">
        <BrandLogo href="/" />

        <nav className="hidden items-center gap-7 md:flex" aria-label="Main navigation">
          {NAV_LINKS.map((item) => {
            const active =
              item.href === "/"
                ? pathname === "/"
                : pathname.startsWith(item.href.split("#")[0]) && item.href !== "/#features";
            return (
              <Link
                key={item.href}
                href={item.href}
                className={cn(
                  "relative py-1 font-mono text-sm transition-colors hover:text-orange-500",
                  active ? "text-orange-500 font-medium" : "text-muted-foreground"
                )}
              >
                {item.label}
                {active && (
                  <span className="absolute inset-x-0 -bottom-0.5 h-0.5 rounded-full bg-orange-500" />
                )}
              </Link>
            );
          })}
        </nav>

        <div className="flex items-center gap-2.5">
          <button
            type="button"
            onClick={toggleTheme}
            aria-label="Toggle color theme"
            className="flex h-9 w-9 items-center justify-center rounded-lg border border-border bg-card text-muted-foreground transition-colors hover:border-orange-500/50 hover:text-foreground"
          >
            {theme === "dark" ? <Sun className="h-4 w-4" /> : <Moon className="h-4 w-4" />}
          </button>

          {hasToken ? (
            <Link
              href="/dashboard"
              className="inline-flex h-9 items-center rounded-lg bg-orange-500 px-4 font-mono text-xs font-semibold text-white transition-colors hover:bg-orange-600"
            >
              Dashboard
            </Link>
          ) : (
            <Link
              href="/login"
              className="inline-flex h-9 items-center rounded-lg border border-orange-500/50 bg-orange-500/10 px-4 font-mono text-xs font-semibold text-orange-500 transition-colors hover:bg-orange-500 hover:text-white"
            >
              Sign In
            </Link>
          )}
        </div>
      </div>
    </header>
  );
}
