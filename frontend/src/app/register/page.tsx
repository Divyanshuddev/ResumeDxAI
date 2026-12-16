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
  User as UserIcon,
} from "lucide-react";
import { BrandLogo } from "@/components/common/Logo";
import { Navbar } from "@/components/common/Navbar";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { authApi } from "@/services/api";

const registerSchema = z.object({
  full_name: z.string().min(2, "Full name must be at least 2 characters"),
  email: z.string().email("Enter a valid email address"),
  password: z.string().min(8, "Use at least 8 characters"),
  acceptTerms: z.boolean().refine((v) => v === true, "Please accept the terms to continue"),
});

type RegisterFormValues = z.infer<typeof registerSchema>;

export default function RegisterPage() {
  const router = useRouter();
  const [showPassword, setShowPassword] = useState(false);
  const [serverError, setServerError] = useState<string | null>(null);

  const {
    register,
    handleSubmit,
    formState: { errors, isSubmitting },
  } = useForm<RegisterFormValues>({
    resolver: zodResolver(registerSchema),
    defaultValues: { acceptTerms: false },
  });

  const onSubmit = async (values: RegisterFormValues) => {
    setServerError(null);
    try {
      await authApi.register({
        full_name: values.full_name,
        email: values.email,
        password: values.password,
      });
      router.push("/dashboard");
    } catch (err) {
      setServerError(err instanceof Error ? err.message : "Unable to create account.");
    }
  };

  return (
    <div className="bg-tech-grid min-h-screen bg-background">
      <Navbar />

      <main className="mx-auto grid max-w-6xl items-center gap-10 px-4 py-12 sm:px-6 lg:grid-cols-2 lg:py-16">
        {/* Left Brand Column (inspired by Image 7) */}
        <div className="hidden lg:block">
          <div className="inline-flex items-center gap-2 font-mono text-xs uppercase tracking-wider text-orange-500">
            <span className="h-2 w-2 rounded-sm bg-orange-500" />
            AI-Powered Resume Builder
          </div>
          <h1 className="mt-4 text-4xl font-bold tracking-tight">
            Build a Better Career <span className="text-orange-500">with AI</span>
          </h1>
          <p className="mt-3 max-w-md text-sm leading-relaxed text-muted-foreground">
            Create ATS-friendly resumes with 5 clean templates, conversational editing, and
            real-time A4 preview. Start with a 3-day free trial — then ₹29/month.
          </p>

          <div className="mt-8 grid max-w-md grid-cols-3 gap-4 border-y border-border/70 py-5">
            <div>
              <FileText className="h-5 w-5 text-orange-500" />
              <div className="mt-2 font-mono text-xs font-medium">Natural Language</div>
            </div>
            <div>
              <Layers className="h-5 w-5 text-orange-500" />
              <div className="mt-2 font-mono text-xs font-medium">5 Templates</div>
            </div>
            <div>
              <TrendingUp className="h-5 w-5 text-orange-500" />
              <div className="mt-2 font-mono text-xs font-medium">3-Day Free Trial</div>
            </div>
          </div>

          <div className="mt-8 rounded-2xl border border-orange-500/30 bg-card p-5 text-xs text-muted-foreground">
            <div className="font-mono text-xs font-bold text-orange-500">
              Transparent Pricing: 3 Days Free → ₹29/month
            </div>
            <p className="mt-1.5 leading-relaxed">
              Your account starts safely with zero charges. Activate your 3-day free trial inside
              your dashboard when you&apos;re ready for AI editing and PDF exports.
            </p>
          </div>
        </div>

        {/* Right Sign Up Card */}
        <div className="mx-auto w-full max-w-md rounded-2xl border border-border bg-card p-7 shadow-2xl">
          <BrandLogo href="/" />
          <h2 className="mt-5 text-2xl font-bold">Create your account</h2>
          <p className="mt-1 font-mono text-xs text-muted-foreground">
            Join ResumeDxAI and design your resume through conversation
          </p>

          <form onSubmit={handleSubmit(onSubmit)} className="mt-6 space-y-4">
            <div>
              <label className="mb-1.5 block font-mono text-xs font-medium" htmlFor="reg-name">
                Full name
              </label>
              <div className="relative">
                <UserIcon className="pointer-events-none absolute left-3 top-3 h-4 w-4 text-muted-foreground" />
                <Input
                  id="reg-name"
                  placeholder="Alex Johnson"
                  className="pl-9"
                  {...register("full_name")}
                />
              </div>
              {errors.full_name && (
                <p className="mt-1 text-xs text-destructive">{errors.full_name.message}</p>
              )}
            </div>

            <div>
              <label className="mb-1.5 block font-mono text-xs font-medium" htmlFor="reg-email">
                Email address
              </label>
              <div className="relative">
                <Mail className="pointer-events-none absolute left-3 top-3 h-4 w-4 text-muted-foreground" />
                <Input
                  id="reg-email"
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
              <label className="mb-1.5 block font-mono text-xs font-medium" htmlFor="reg-password">
                Password
              </label>
              <div className="relative">
                <Lock className="pointer-events-none absolute left-3 top-3 h-4 w-4 text-muted-foreground" />
                <Input
                  id="reg-password"
                  type={showPassword ? "text" : "password"}
                  placeholder="Create a strong password (min 8 chars)"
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

            <label className="flex items-start gap-2 text-xs text-muted-foreground">
              <input
                type="checkbox"
                className="mt-0.5 rounded border-border accent-orange-500"
                {...register("acceptTerms")}
              />
              <span>
                Start my 3-day free trial immediately at ₹0 (no card or payment required). After
                the 3 days end, subscribing costs ₹29/month (INR).
              </span>
            </label>
            {errors.acceptTerms && (
              <p className="text-xs text-destructive">{errors.acceptTerms.message}</p>
            )}

            {serverError && (
              <div className="rounded-lg border border-destructive/40 bg-destructive/10 px-3 py-2 text-xs text-destructive">
                {serverError}
              </div>
            )}

            <Button type="submit" disabled={isSubmitting} className="h-11 w-full font-mono">
              {isSubmitting ? <Loader2 className="h-4 w-4 animate-spin" /> : "Create Account"}
              {!isSubmitting && <ArrowRight className="h-4 w-4" />}
            </Button>
          </form>

          <p className="mt-6 text-center font-mono text-xs text-muted-foreground">
            Already have an account?{" "}
            <Link href="/login" className="font-semibold text-orange-500 hover:underline">
              Sign In
            </Link>
          </p>
        </div>
      </main>
    </div>
  );
}
