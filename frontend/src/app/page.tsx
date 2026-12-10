"use client";

import React from "react";
import Link from "next/link";
import { ArrowRight, CheckCircle2, FileText, Layers, SearchCheck, Sparkles } from "lucide-react";
import { BriefReadyLogo } from "@/components/BriefReadyLogo";
import { useAuth } from "@/lib/auth-context";
import "./landing.css";

const FEATURE_CARDS = [
  {
    title: "Evidence Classification",
    description:
      "Confirmed, Missing, Unclear, and Conflicting requirements linked directly to source text.",
    Icon: SearchCheck,
    iconColor: "text-[#008C9E]",
    cardDelay: "280ms",
    floatDelay: "0s",
  },
  {
    title: "Deterministic Validation",
    description:
      "Rule-based completeness scoring, duplicate checks, and human review workflows.",
    Icon: CheckCircle2,
    iconColor: "text-[#7138E8]",
    cardDelay: "380ms",
    floatDelay: "0.7s",
  },
  {
    title: "Scope Generator",
    description:
      "Separates Included, Excluded, and AI-suggested Additional Requirements cleanly.",
    Icon: Layers,
    iconColor: "text-[#008C9E]",
    cardDelay: "480ms",
    floatDelay: "1.4s",
  },
  {
    title: "Proposals & Exports",
    description:
      "Editable briefs, 15-section client proposals, version history, and PDF/DOCX downloads.",
    Icon: FileText,
    iconColor: "text-[#10B981]",
    cardDelay: "580ms",
    floatDelay: "2.1s",
  },
] as const;

export default function HomePage() {
  const { user } = useAuth();

  return (
    <div className="min-h-screen bg-[#E8F2FA] text-[#102746] flex flex-col overflow-x-hidden">
      <header className="border-b border-[#C5DCE8] bg-[#FFFFFF]/90 backdrop-blur-md">
        <div className="max-w-6xl mx-auto px-4 sm:px-6 py-4 flex items-center justify-between gap-3">
          <BriefReadyLogo variant="light-bg" />
          <div className="flex items-center gap-2.5 sm:gap-3">
            {user ? (
              <Link
                href="/dashboard"
                className="group br-btn-primary inline-flex items-center gap-2 rounded-xl bg-gradient-to-r from-[#00AFC0] to-[#007C91] px-4 py-2 text-sm font-semibold text-white shadow-sm"
              >
                Open Workspace{" "}
                <ArrowRight className="w-4 h-4 transition-transform duration-200 group-hover:translate-x-0.5" />
              </Link>
            ) : (
              <>
                <Link
                  href="/login"
                  className="br-btn-secondary rounded-xl border border-[#C5DCE8] bg-[#FFFFFF] px-3.5 sm:px-4 py-2 text-sm font-medium text-[#40566F] hover:text-[#102746]"
                >
                  Sign In
                </Link>
                <Link
                  href="/signup"
                  className="br-btn-primary rounded-xl bg-gradient-to-r from-[#00AFC0] to-[#007C91] px-3.5 sm:px-4 py-2 text-sm font-semibold text-white shadow-sm"
                >
                  Sign Up
                </Link>
              </>
            )}
          </div>
        </div>
      </header>

      <main className="flex-1 max-w-6xl w-full mx-auto px-4 sm:px-6 py-8 sm:py-14 flex flex-col justify-center gap-8 sm:gap-12">
        <section className="br-hero-enter relative overflow-hidden rounded-3xl border border-[#C5DCE8] bg-gradient-to-br from-[#E0F1F7] to-[#CBEAF0] p-6 sm:p-10 md:p-12 shadow-[0_16px_40px_-18px_rgba(16,39,70,0.18)]">
          <div
            className="br-hero-light-a pointer-events-none absolute -top-24 -left-16 h-72 w-72 rounded-full opacity-80 blur-2xl"
            aria-hidden="true"
          />
          <div
            className="br-hero-light-b pointer-events-none absolute -bottom-24 -right-12 h-80 w-80 rounded-full opacity-75 blur-2xl"
            aria-hidden="true"
          />

          <div className="relative z-10 max-w-3xl space-y-5">
            <span
              className="br-block-reveal inline-flex items-center gap-2 rounded-full border border-[#C5DCE8] bg-[#FFFFFF] px-3.5 py-1 text-xs font-semibold text-[#008C9E] shadow-[0_2px_10px_-4px_rgba(16,39,70,0.12)]"
              style={{ animationDelay: "60ms" }}
            >
              <Sparkles className="w-3.5 h-3.5 text-[#008C9E]" />
              AI-Powered Project Brief Generator
            </span>

            <h1 className="text-3xl sm:text-4xl md:text-5xl font-bold tracking-tight leading-tight text-[#102746]">
              <span className="br-headline-line" style={{ animationDelay: "120ms" }}>
                Turn vague ideas into{" "}
              </span>
              <span className="br-headline-line br-teal-gradient-text">
                clear, complete and actionable
              </span>
              <span className="br-headline-line" style={{ animationDelay: "340ms" }}>
                {" "}
                project briefs.
              </span>
            </h1>

            <p
              className="br-block-reveal text-sm sm:text-base md:text-lg text-[#40566F] leading-relaxed"
              style={{ animationDelay: "420ms" }}
            >
              BriefReady extracts requirements with verbatim source evidence, identifies gaps and
              contradictions, clarifies open decisions, defines project scope, and generates
              client-ready proposals and PDF/DOCX deliverables.
            </p>

            <div
              className="br-block-reveal flex flex-wrap gap-3 pt-2"
              style={{ animationDelay: "500ms" }}
            >
              <Link
                href={user ? "/projects/new" : "/signup"}
                className="group br-btn-primary inline-flex items-center gap-2 rounded-2xl bg-gradient-to-r from-[#00AFC0] to-[#007C91] px-5 sm:px-6 py-3 text-sm font-semibold text-white shadow-md"
              >
                Start Creating Project Briefs
                <ArrowRight className="w-4 h-4 transition-transform duration-200 group-hover:translate-x-1" />
              </Link>
              <Link
                href={user ? "/dashboard" : "/login"}
                className="br-btn-secondary inline-flex items-center gap-2 rounded-2xl border border-[#C5DCE8] bg-[#FFFFFF] px-5 sm:px-6 py-3 text-sm font-semibold text-[#102746]"
              >
                Open Workspace
              </Link>
            </div>
          </div>
        </section>

        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-5">
          {FEATURE_CARDS.map(({ title, description, Icon, iconColor, cardDelay, floatDelay }) => (
            <div key={title} className="br-card-slot" style={{ animationDelay: cardDelay }}>
              <div className="br-feature-card h-full rounded-2xl border border-[#C5DCE8] bg-[#FFFFFF] p-6 shadow-sm space-y-2">
                <div className="inline-flex br-icon-float" style={{ animationDelay: floatDelay }}>
                  <Icon className={`w-6 h-6 ${iconColor}`} />
                </div>
                <h2 className="font-semibold text-base text-[#102746]">{title}</h2>
                <p className="text-xs text-[#40566F] leading-relaxed">{description}</p>
              </div>
            </div>
          ))}
        </div>
      </main>
    </div>
  );
}
