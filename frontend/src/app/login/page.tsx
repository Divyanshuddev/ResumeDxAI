"use client";

import React, { useState } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { useForm } from "react-hook-form";
import { zodResolver } from "@hookform/resolvers/zod";
import { z } from "zod";
import {
  ArrowRight,
  Eye,
  EyeOff,
  FileText,
  Layers,
  Loader2,
  Lock,
  Mail,
  TrendingUp,
} from "lucide-react";
import { BrandLogo } from "@/components/common/Logo";
import { Navbar } from "@/components/common/Navbar";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { authApi } from "@/services/api";

const loginSchema = z.object({
  email: z.string().email("Enter a valid email address"),
  password: z.string().min(1, "Password is required"),
});

type LoginFormValues = z.infer<typeof loginSchema>;

export default function LoginPage() {
  const router = useRouter();
  const [showPassword, setShowPassword] = useState(false);
  const [serverError, setServerError] = useState<string | null>(null);

  const {
    register,
    handleSubmit,
    formState: { errors, isSubmitting },
  } = useForm<LoginFormValues>({
    resolver: zodResolver(loginSchema),
  });

  const onSubmit = async (values: LoginFormValues) => {
    setServerError(null);
    try {
      await authApi.login(values);
      router.push("/dashboard");
    } catch (err) {
      setServerError(err instanceof Error ? err.message : "Unable to sign in.");
    }
  };

  return (
    <div className="bg-tech-grid min-h-screen bg-background">
      <Navbar />

      <main className="mx-auto grid max-w-6xl items-center gap-10 px-4 py-12 sm:px-6 lg:grid-cols-2 lg:py-16">
        {/* Left Brand Showcase Column (inspired by Image 5) */}
        <div className="hidden lg:block">
          <div className="inline-flex items-center gap-2 font-mono text-xs uppercase tracking-wider text-orange-500">
            <span className="h-2 w-2 rounded-sm bg-orange-500" />
            AI-Powered Resume Builder
          </div>
          <h1 className="mt-4 text-4xl font-bold tracking-tight">
            Build a Better Career <span className="text-orange-500">with AI</span>
          </h1>
          <p className="mt-3 max-w-md text-sm leading-relaxed text-muted-foreground">
            Your Resume. Your Vision. AI-Powered. Pick up right where you left off with live
            version history and natural-language editing.
          </p>

          <div className="mt-8 grid max-w-md grid-cols-3 gap-4 border-y border-border/70 py-5">
            <div>
              <FileText className="h-5 w-5 text-orange-500" />
              <div className="mt-2 font-mono text-xs font-medium">AI-Powered Edits</div>
            </div>
            <div>
              <Layers className="h-5 w-5 text-orange-500" />
              <div className="mt-2 font-mono text-xs font-medium">5 Clean Templates</div>
            </div>
            <div>
              <TrendingUp className="h-5 w-5 text-orange-500" />
              <div className="mt-2 font-mono text-xs font-medium">ATS Matching</div>
            </div>
          </div>

          {/* Tilted Resume Preview Visual */}
          <div className="mt-8 max-w-sm -rotate-2 rounded-2xl border border-orange-500/40 bg-white p-5 text-slate-900 shadow-2xl">
            <div className="flex items-center gap-3 border-b border-slate-200 pb-3">
              <span className="flex h-9 w-9 items-center justify-center rounded-full bg-orange-500 font-bold text-white">
                AJ
              </span>
              <div>
                <div className="text-sm font-bold">Alex Johnson</div>
                <div className="text-xs text-slate-500">Full Stack Engineer</div>
              </div>
            </div>
            <div className="mt-3 space-y-2">
              <div className="font-mono text-[10px] font-bold uppercase text-slate-800">
                Experience
              </div>
              <div className="h-2 w-full rounded bg-slate-200" />
              <div className="h-2 w-4/5 rounded bg-slate-200" />
              <div className="pt-1 font-mono text-[10px] font-bold uppercase text-slate-800">
                Skills
              </div>
              <div className="flex gap-1.5">
                <span className="h-4 w-14 rounded bg-slate-200" />
                <span className="h-4 w-16 rounded bg-slate-200" />
                <span className="h-4 w-12 rounded bg-slate-200" />
              </div>
            </div>
          </div>
        </div>

        {/* Right Sign In Card */}
        <div className="mx-auto w-full max-w-md rounded-2xl border border-border bg-card p-7 shadow-2xl">
          <BrandLogo href="/" />
          <h2 className="mt-5 text-2xl font-bold">Welcome Back</h2>
          <p className="mt-1 font-mono text-xs text-muted-foreground">
            Sign in to your ResumeDxAI workspace
          </p>

          <form onSubmit={handleSubmit(onSubmit)} className="mt-6 space-y-4">
            <div>
              <label className="mb-1.5 block font-mono text-xs font-medium" htmlFor="login-email">
                Email address
              </label>
              <div className="relative">
                <Mail className="pointer-events-none absolute left-3 top-3 h-4 w-4 text-muted-foreground" />
                <Input
                  id="login-email"
                  type="email"
                  placeholder="you@example.com"
                  className="pl-9"
                  {...register("email")}
                />
              </div>
              {errors.email && (
                <p className="mt-1 text-xs text-destructive">{errors.email.message}</p>
              )}
            </div>

            <div>
              <label className="mb-1.5 block font-mono text-xs font-medium" htmlFor="login-password">
                Password
              </label>
              <div className="relative">
                <Lock className="pointer-events-none absolute left-3 top-3 h-4 w-4 text-muted-foreground" />
                <Input
                  id="login-password"
                  type={showPassword ? "text" : "password"}
                  placeholder="Enter your password"
                  className="pl-9 pr-10"
                  {...register("password")}
                />
                <button
                  type="button"
                  onClick={() => setShowPassword((v) => !v)}
                  aria-label="Toggle password visibility"
                  className="absolute right-3 top-2.5 text-muted-foreground hover:text-foreground"
                >
                  {showPassword ? <EyeOff className="h-4 w-4" /> : <Eye className="h-4 w-4" />}
                </button>
              </div>
              {errors.password && (
                <p className="mt-1 text-xs text-destructive">{errors.password.message}</p>
              )}
            </div>

            {serverError && (
              <div className="rounded-lg border border-destructive/40 bg-destructive/10 px-3 py-2 text-xs text-destructive">
                {serverError}
              </div>
            )}

            <Button type="submit" disabled={isSubmitting} className="h-11 w-full font-mono">
              {isSubmitting ? <Loader2 className="h-4 w-4 animate-spin" /> : "Login"}
              {!isSubmitting && <ArrowRight className="h-4 w-4" />}
            </Button>
          </form>

          <p className="mt-6 text-center font-mono text-xs text-muted-foreground">
            Don&apos;t have an account?{" "}
            <Link href="/register" className="font-semibold text-orange-500 hover:underline">
              Create Account
            </Link>
          </p>
        </div>
      </main>
    </div>
  );
}
