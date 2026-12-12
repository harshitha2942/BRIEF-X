"use client";

import React, { useEffect, useState } from "react";
import Link from "next/link";
import { Loader2 } from "lucide-react";
import { BriefReadyLogo } from "@/components/BriefReadyLogo";
import { ErrorBanner } from "@/components/FeedbackBanner";
import { useAuth } from "@/lib/auth-context";

export default function LoginPage() {
  const { login } = useAuth();
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [submitting, setSubmitting] = useState(false);

  useEffect(() => {
    if (typeof window === "undefined") return;
    const params = new URLSearchParams(window.location.search);
    if (params.get("demo") === "1") {
      Promise.resolve().then(() => {
        setEmail("harshu@gmail.com");
        setPassword("harshitha");
      });
    }
  }, []);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);
    setSubmitting(true);
    try {
      await login(email, password);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Login failed.");
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="min-h-screen bg-[#F1F7FF] flex items-center justify-center p-4">
      <div className="w-full max-w-md rounded-3xl border border-[#DCEAF5] bg-white p-8 shadow-[0_16px_40px_-16px_rgba(16,36,73,0.16)] space-y-6">
        <div className="space-y-3">
          <BriefReadyLogo variant="light-bg" />
          <div>
            <h1 className="text-xl font-bold text-[#102449]">Sign in to your workspace</h1>
            <p className="text-xs text-[#60738F]">
              Access your project requests, briefs, scopes, and proposals.
            </p>
          </div>
        </div>

        <ErrorBanner message={error} onDismiss={() => setError(null)} />

        <form onSubmit={handleSubmit} className="space-y-4">
          <div className="space-y-1.5">
            <label className="text-xs font-semibold text-[#102449]">Email address</label>
            <input
              type="email"
              required
              value={email}
              onChange={(e) => setEmail(e.target.value)}
              placeholder="you@company.com"
              className="w-full rounded-xl border border-[#DCEAF5] bg-[#F8FBFF] px-3.5 py-2.5 text-sm text-[#102449] focus:border-[#06C8D8] focus:outline-none"
            />
          </div>

          <div className="space-y-1.5">
            <label className="text-xs font-semibold text-[#102449]">Password</label>
            <input
              type="password"
              required
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              placeholder="••••••••"
              className="w-full rounded-xl border border-[#DCEAF5] bg-[#F8FBFF] px-3.5 py-2.5 text-sm text-[#102449] focus:border-[#06C8D8] focus:outline-none"
            />
          </div>

          <button
            type="submit"
            disabled={submitting}
            className="w-full inline-flex items-center justify-center gap-2 rounded-xl bg-gradient-to-r from-[#06C8D8] to-[#087E98] px-4 py-2.5 text-sm font-semibold text-white shadow-sm hover:opacity-95 transition disabled:opacity-50"
          >
            {submitting && <Loader2 className="w-4 h-4 animate-spin" />}
            {submitting ? "Signing in..." : "Sign in"}
          </button>
        </form>

        <p className="text-center text-xs text-[#60738F]">
          Don&apos;t have an account?{" "}
          <Link href="/signup" className="text-[#087E98] font-semibold hover:underline">
            Create an account
          </Link>
        </p>
      </div>
    </div>
  );
}
