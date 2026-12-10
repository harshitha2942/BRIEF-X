"use client";

import React, { useState } from "react";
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
    <div className="min-h-screen bg-[#FAF7EE] flex items-center justify-center p-4">
      <div className="w-full max-w-md rounded-3xl border border-[#E2DCCB] bg-[#FFFFFF] p-8 shadow-[0_16px_40px_-16px_rgba(49,55,43,0.14)] space-y-6">
        <div className="space-y-3">
          <BriefReadyLogo variant="light-bg" />
          <div>
            <h1 className="text-xl font-bold text-[#31372B]">Sign in to your workspace</h1>
            <p className="text-xs text-[#5E6556]">
              Access your project requests, briefs, scopes, and proposals.
            </p>
          </div>
        </div>

        <ErrorBanner message={error} onDismiss={() => setError(null)} />

        <form onSubmit={handleSubmit} className="space-y-4">
          <div className="space-y-1.5">
            <label className="text-xs font-semibold text-[#31372B]">Email address</label>
            <input
              type="email"
              required
              value={email}
              onChange={(e) => setEmail(e.target.value)}
              placeholder="you@company.com"
              className="w-full rounded-xl border border-[#D6CFBC] bg-[#FAF7EE]/70 px-3.5 py-2.5 text-sm text-[#31372B] placeholder:text-[#5E6556]/60 focus:border-[#31372B] focus:bg-[#FFFFFF] focus:outline-none"
            />
          </div>

          <div className="space-y-1.5">
            <label className="text-xs font-semibold text-[#31372B]">Password</label>
            <input
              type="password"
              required
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              placeholder="••••••••"
              className="w-full rounded-xl border border-[#D6CFBC] bg-[#FAF7EE]/70 px-3.5 py-2.5 text-sm text-[#31372B] placeholder:text-[#5E6556]/60 focus:border-[#31372B] focus:bg-[#FFFFFF] focus:outline-none"
            />
          </div>

          <button
            type="submit"
            disabled={submitting}
            className="w-full inline-flex items-center justify-center gap-2 rounded-xl bg-[#31372B] hover:bg-[#23281F] px-4 py-2.5 text-sm font-semibold text-[#FAF7EE] shadow-sm transition disabled:opacity-50"
          >
            {submitting && <Loader2 className="w-4 h-4 animate-spin" />}
            {submitting ? "Signing in..." : "Sign in"}
          </button>
        </form>

        <p className="text-center text-xs text-[#5E6556]">
          Don&apos;t have an account?{" "}
          <Link href="/signup" className="text-[#31372B] font-semibold hover:underline">
            Create an account
          </Link>
        </p>
      </div>
    </div>
  );
}
