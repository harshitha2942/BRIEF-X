"use client";

import React from "react";
import Link from "next/link";
import { ArrowRight, CheckCircle2, FileText, Layers, SearchCheck, Sparkles } from "lucide-react";
import { BriefReadyLogo } from "@/components/BriefReadyLogo";
import { useAuth } from "@/lib/auth-context";

export default function HomePage() {
  const { user } = useAuth();

  return (
    <div className="min-h-screen bg-[#E8F2FA] text-[#102746] flex flex-col">
      <header className="border-b border-[#C5DCE8] bg-[#FFFFFF]/90 backdrop-blur-md">
        <div className="max-w-6xl mx-auto px-6 py-4 flex items-center justify-between">
          <BriefReadyLogo variant="light-bg" />
          <div className="flex items-center gap-3">
            {user ? (
              <Link
                href="/dashboard"
                className="inline-flex items-center gap-2 rounded-xl bg-gradient-to-r from-[#00AFC0] to-[#007C91] px-4 py-2 text-sm font-semibold text-white shadow-sm hover:opacity-95"
              >
                Open Dashboard <ArrowRight className="w-4 h-4" />
              </Link>
            ) : (
              <>
                <Link
                  href="/login"
                  className="rounded-xl border border-[#C5DCE8] bg-[#FFFFFF] px-4 py-2 text-sm font-medium text-[#40566F] hover:text-[#102746]"
                >
                  Sign in
                </Link>
                <Link
                  href="/signup"
                  className="rounded-xl bg-gradient-to-r from-[#00AFC0] to-[#007C91] px-4 py-2 text-sm font-semibold text-white shadow-sm hover:opacity-95"
                >
                  Get Started
                </Link>
              </>
            )}
          </div>
        </div>
      </header>

      <main className="flex-1 max-w-6xl mx-auto px-6 py-14 flex flex-col justify-center gap-12">
        <section className="rounded-3xl border border-[#C5DCE8] bg-gradient-to-br from-[#E0F1F7] to-[#CBEAF0] p-8 sm:p-12 shadow-[0_16px_40px_-18px_rgba(16,39,70,0.18)]">
          <div className="max-w-3xl space-y-5">
            <span className="inline-flex items-center gap-2 rounded-full border border-[#C5DCE8] bg-[#FFFFFF] px-3.5 py-1 text-xs font-semibold text-[#008C9E]">
              <Sparkles className="w-3.5 h-3.5 text-[#008C9E]" />
              AI-Powered Project Brief Generator
            </span>
            <h1 className="text-4xl sm:text-5xl font-bold tracking-tight leading-tight text-[#102746]">
              Turn vague ideas into{" "}
              <span className="text-[#008C9E]">clear, complete and actionable</span>{" "}
              project briefs.
            </h1>
            <p className="text-base sm:text-lg text-[#40566F] leading-relaxed">
              BriefReady extracts requirements with verbatim source evidence, identifies gaps and
              contradictions, clarifies open decisions, defines project scope, and generates
              client-ready proposals and PDF/DOCX deliverables.
            </p>
            <div className="flex flex-wrap gap-3 pt-2">
              <Link
                href={user ? "/projects/new" : "/signup"}
                className="inline-flex items-center gap-2 rounded-2xl bg-gradient-to-r from-[#00AFC0] to-[#007C91] px-6 py-3 text-sm font-semibold text-white shadow-md hover:opacity-95 transition"
              >
                Start Creating Project Briefs <ArrowRight className="w-4 h-4" />
              </Link>
              <Link
                href={user ? "/dashboard" : "/login"}
                className="inline-flex items-center gap-2 rounded-2xl border border-[#C5DCE8] bg-[#FFFFFF] px-6 py-3 text-sm font-semibold text-[#102746] hover:border-[#008C9E] transition"
              >
                Open Workspace
              </Link>
            </div>
          </div>
        </section>

        <div className="grid grid-cols-1 md:grid-cols-4 gap-5">
          <div className="rounded-2xl border border-[#C5DCE8] bg-[#FFFFFF] p-6 shadow-sm space-y-2">
            <SearchCheck className="w-6 h-6 text-[#008C9E]" />
            <h2 className="font-semibold text-base text-[#102746]">Evidence Classification</h2>
            <p className="text-xs text-[#40566F] leading-relaxed">
              Confirmed, Missing, Unclear, and Conflicting requirements linked directly to source text.
            </p>
          </div>
          <div className="rounded-2xl border border-[#C5DCE8] bg-[#FFFFFF] p-6 shadow-sm space-y-2">
            <CheckCircle2 className="w-6 h-6 text-[#7138E8]" />
            <h2 className="font-semibold text-base text-[#102746]">Deterministic Validation</h2>
            <p className="text-xs text-[#40566F] leading-relaxed">
              Rule-based completeness scoring, duplicate checks, and human review workflows.
            </p>
          </div>
          <div className="rounded-2xl border border-[#C5DCE8] bg-[#FFFFFF] p-6 shadow-sm space-y-2">
            <Layers className="w-6 h-6 text-[#008C9E]" />
            <h2 className="font-semibold text-base text-[#102746]">Scope Generator</h2>
            <p className="text-xs text-[#40566F] leading-relaxed">
              Separates Included, Excluded, and AI-suggested Additional Requirements cleanly.
            </p>
          </div>
          <div className="rounded-2xl border border-[#C5DCE8] bg-[#FFFFFF] p-6 shadow-sm space-y-2">
            <FileText className="w-6 h-6 text-[#10B981]" />
            <h2 className="font-semibold text-base text-[#102746]">Proposals &amp; Exports</h2>
            <p className="text-xs text-[#40566F] leading-relaxed">
              Editable briefs, 15-section client proposals, version history, and PDF/DOCX downloads.
            </p>
          </div>
        </div>
      </main>
    </div>
  );
}
