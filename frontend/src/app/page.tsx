"use client";

import React from "react";
import Link from "next/link";
import {
  ArrowRight,
  Bell,
  CheckCircle2,
  FileText,
  GitCompare,
  Globe,
  Layers,
  Lock,
  SearchCheck,
  Share2,
  Sparkles,
} from "lucide-react";
import { LandingBrandLogo } from "@/components/LandingBrandLogo";
import { LandingProductShowcase } from "@/components/LandingProductShowcase";
import { useAuth } from "@/lib/auth-context";
import "./landing.css";

export default function HomePage() {
  const { user } = useAuth();

  return (
    <div className="min-h-screen bg-[#E8F2FA] text-[#102746] flex flex-col">
      {/* Top Navbar */}
      <header className="sticky top-0 z-30 border-b border-[#C5DCE8] bg-[#FFFFFF]/90 backdrop-blur-md">
        <div className="max-w-6xl mx-auto px-4 sm:px-6 py-3.5 flex flex-wrap items-center justify-between gap-3">
          <Link href="/" aria-label="BriefReady Home" className="focus:outline-none">
            <LandingBrandLogo size="sm" />
          </Link>

          <nav className="flex flex-wrap items-center gap-2.5 sm:gap-3">
            {user ? (
              <>
                <Link
                  href="/login"
                  className="rounded-xl border border-[#C5DCE8] bg-[#FFFFFF] px-3.5 py-2 text-sm font-medium text-[#40566F] hover:text-[#102746] hover:border-[#008C9E] transition"
                >
                  Sign In
                </Link>
                <Link
                  href="/signup"
                  className="rounded-xl border border-[#C5DCE8] bg-[#FFFFFF] px-3.5 py-2 text-sm font-medium text-[#008C9E] hover:border-[#008C9E] transition"
                >
                  Get Started
                </Link>
                <Link
                  href="/dashboard"
                  className="inline-flex items-center gap-2 rounded-xl bg-gradient-to-r from-[#00AFC0] to-[#007C91] px-4 py-2 text-sm font-semibold text-white shadow-sm hover:opacity-95 transition"
                >
                  Open Workspace <ArrowRight className="w-4 h-4" />
                </Link>
              </>
            ) : (
              <>
                <Link
                  href="/login"
                  className="rounded-xl border border-[#C5DCE8] bg-[#FFFFFF] px-4 py-2 text-sm font-medium text-[#40566F] hover:text-[#102746] hover:border-[#008C9E] transition"
                >
                  Sign In
                </Link>
                <Link
                  href="/signup"
                  className="inline-flex items-center gap-1.5 rounded-xl bg-gradient-to-r from-[#00AFC0] to-[#007C91] px-4 py-2 text-sm font-semibold text-white shadow-sm hover:opacity-95 transition"
                >
                  Get Started <ArrowRight className="w-4 h-4" />
                </Link>
              </>
            )}
          </nav>
        </div>
      </header>

      <main className="flex-1 max-w-6xl mx-auto w-full px-4 sm:px-6 py-10 sm:py-14 space-y-12">
        {/* Hero Section */}
        <section className="relative overflow-hidden rounded-3xl border border-[#C5DCE8] bg-gradient-to-br from-[#E0F1F7] to-[#CBEAF0] p-7 sm:p-12 shadow-[0_18px_46px_-20px_rgba(16,39,70,0.2)]">
          <div className="br-landing-hero-aura pointer-events-none absolute inset-0" aria-hidden="true" />
          <div className="relative grid grid-cols-1 lg:grid-cols-12 gap-8 items-center">
            <div className="lg:col-span-7 space-y-5">
              <span className="inline-flex items-center gap-2 rounded-full border border-[#C5DCE8] bg-[#FFFFFF] px-3.5 py-1 text-xs font-semibold text-[#008C9E] shadow-xs">
                <Sparkles className="w-3.5 h-3.5 text-[#008C9E]" />
                Requirement Intelligence &amp; Client Collaboration
              </span>

              <h1 className="text-3xl sm:text-5xl font-extrabold tracking-tight leading-[1.12] text-[#102746]">
                Turn vague client requests into{" "}
                <span className="text-[#008C9E]">verified, unambiguous</span>{" "}
                project briefs.
              </h1>

              <p className="text-base sm:text-lg text-[#40566F] leading-relaxed max-w-2xl">
                AI proposes. Deterministic checks validate. Humans approve. Extract multilingual
                requirements linked to verbatim evidence, collaborate via zero-login client portals,
                control scope boundaries, and export approved briefs and proposals.
              </p>

              <div className="flex flex-wrap gap-3 pt-2">
                <Link
                  href="/signup"
                  className="inline-flex items-center gap-2 rounded-2xl bg-gradient-to-r from-[#00AFC0] to-[#007C91] px-6 py-3 text-sm font-semibold text-white shadow-md hover:opacity-95 transition"
                >
                  Get Started Free <ArrowRight className="w-4 h-4" />
                </Link>
                <Link
                  href={user ? "/dashboard" : "/login"}
                  className="inline-flex items-center gap-2 rounded-2xl border border-[#C5DCE8] bg-[#FFFFFF] px-6 py-3 text-sm font-semibold text-[#102746] hover:border-[#008C9E] transition"
                >
                  Open Workspace
                </Link>
              </div>
            </div>

            {/* Hero Brand Card & Guarantee Summary */}
            <div className="lg:col-span-5">
              <div className="rounded-3xl border border-[#C5DCE8] bg-[#FFFFFF]/95 p-6 shadow-md space-y-5">
                <LandingBrandLogo size="lg" />
                <div className="space-y-2.5 pt-2 border-t border-[#C5DCE8] text-xs sm:text-sm text-[#40566F]">
                  <div className="flex items-start gap-2.5">
                    <CheckCircle2 className="w-4 h-4 text-[#008C9E] shrink-0 mt-0.5" />
                    <span>
                      <strong className="text-[#102746]">No Silent Hallucinations:</strong> Unverified AI
                      assumptions are downgraded automatically.
                    </span>
                  </div>
                  <div className="flex items-start gap-2.5">
                    <Globe className="w-4 h-4 text-[#008C9E] shrink-0 mt-0.5" />
                    <span>
                      <strong className="text-[#102746]">Multilingual Preservation:</strong> Original Hindi,
                      Tamil, Telugu &amp; English spans stay intact.
                    </span>
                  </div>
                  <div className="flex items-start gap-2.5">
                    <Lock className="w-4 h-4 text-[#008C9E] shrink-0 mt-0.5" />
                    <span>
                      <strong className="text-[#102746]">Secure Collaboration:</strong> SHA-256 hashed
                      client share links with auto-revalidation.
                    </span>
                  </div>
                </div>
              </div>
            </div>
          </div>
        </section>

        {/* Realistic Product Showcase */}
        <section className="space-y-4">
          <div className="flex flex-col sm:flex-row sm:items-end justify-between gap-2">
            <div>
              <span className="text-xs font-bold uppercase tracking-wider text-[#008C9E]">
                Interactive Platform Preview
              </span>
              <h2 className="text-2xl sm:text-3xl font-bold text-[#102746]">
                From messy client message to signed proposal
              </h2>
            </div>
            <p className="text-xs sm:text-sm text-[#40566F]">
              Explore analysis, client portal revalidation, and deliverables below.
            </p>
          </div>
          <LandingProductShowcase />
        </section>

        {/* Core Capabilities Grid */}
        <section className="space-y-4">
          <div>
            <span className="text-xs font-bold uppercase tracking-wider text-[#008C9E]">
              Platform Capabilities
            </span>
            <h2 className="text-2xl sm:text-3xl font-bold text-[#102746]">
              Engineered for precision, traceability, and client clarity
            </h2>
          </div>

          <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-5">
            <div className="rounded-2xl border border-[#C5DCE8] bg-[#FFFFFF] p-6 shadow-sm space-y-2.5">
              <SearchCheck className="w-6 h-6 text-[#008C9E]" />
              <h3 className="font-semibold text-base text-[#102746]">Evidence Classification</h3>
              <p className="text-xs text-[#40566F] leading-relaxed">
                Confirmed, Missing, Unclear, and Conflicting requirements anchored to verbatim source text.
              </p>
            </div>
            <div className="rounded-2xl border border-[#C5DCE8] bg-[#FFFFFF] p-6 shadow-sm space-y-2.5">
              <Share2 className="w-6 h-6 text-[#008C9E]" />
              <h3 className="font-semibold text-base text-[#102746]">Client Collaboration Portal</h3>
              <p className="text-xs text-[#40566F] leading-relaxed">
                Expiring, revocable share links let clients answer questions and approve scope or proposals cleanly.
              </p>
            </div>
            <div className="rounded-2xl border border-[#C5DCE8] bg-[#FFFFFF] p-6 shadow-sm space-y-2.5">
              <GitCompare className="w-6 h-6 text-[#008C9E]" />
              <h3 className="font-semibold text-base text-[#102746]">Version Diff &amp; Impact</h3>
              <p className="text-xs text-[#40566F] leading-relaxed">
                Side-by-side requirement snapshots, reviewer comments, and dependency-aware change impact analysis.
              </p>
            </div>
            <div className="rounded-2xl border border-[#C5DCE8] bg-[#FFFFFF] p-6 shadow-sm space-y-2.5">
              <FileText className="w-6 h-6 text-[#008C9E]" />
              <h3 className="font-semibold text-base text-[#102746]">Multilingual Exports</h3>
              <p className="text-xs text-[#40566F] leading-relaxed">
                13-section briefs and 15-section proposals exported to Unicode PDF and DOCX with full audit logs.
              </p>
            </div>
            <div className="rounded-2xl border border-[#C5DCE8] bg-[#FFFFFF] p-6 shadow-sm space-y-2.5">
              <Globe className="w-6 h-6 text-[#008C9E]" />
              <h3 className="font-semibold text-base text-[#102746]">Multilingual Intelligence</h3>
              <p className="text-xs text-[#40566F] leading-relaxed">
                Supports English, Hindi, Tamil, Telugu, and mixed code-switched requests with bilingual Q&amp;As.
              </p>
            </div>
            <div className="rounded-2xl border border-[#C5DCE8] bg-[#FFFFFF] p-6 shadow-sm space-y-2.5">
              <CheckCircle2 className="w-6 h-6 text-[#7138E8]" />
              <h3 className="font-semibold text-base text-[#102746]">Deterministic Validation</h3>
              <p className="text-xs text-[#40566F] leading-relaxed">
                Rule-based completeness scoring, TF-IDF duplicate detection, and mandatory human review.
              </p>
            </div>
            <div className="rounded-2xl border border-[#C5DCE8] bg-[#FFFFFF] p-6 shadow-sm space-y-2.5">
              <Layers className="w-6 h-6 text-[#008C9E]" />
              <h3 className="font-semibold text-base text-[#102746]">Scope Generator</h3>
              <p className="text-xs text-[#40566F] leading-relaxed">
                Separates Included Features, Excluded Features, and AI-suggested Additional Requirements cleanly.
              </p>
            </div>
            <div className="rounded-2xl border border-[#C5DCE8] bg-[#FFFFFF] p-6 shadow-sm space-y-2.5">
              <Bell className="w-6 h-6 text-[#10B981]" />
              <h3 className="font-semibold text-base text-[#102746]">Smart Notifications</h3>
              <p className="text-xs text-[#40566F] leading-relaxed">
                Email and consent-gated WhatsApp reminders with deduplication and immutable communication logs.
              </p>
            </div>
          </div>
        </section>

        {/* Bottom CTA */}
        <section className="rounded-3xl border border-[#C5DCE8] bg-[#071B35] text-white p-7 sm:p-10 flex flex-col md:flex-row md:items-center justify-between gap-6">
          <div className="space-y-2 max-w-xl">
            <h2 className="text-2xl font-bold">Ready to turn ambiguity into approved deliverables?</h2>
            <p className="text-sm text-cyan-100/80">
              Sign up in seconds or sign in to continue working inside your BriefReady workspace.
            </p>
          </div>
          <div className="flex flex-wrap gap-3 shrink-0">
            <Link
              href="/login"
              className="rounded-xl border border-white/25 bg-white/10 px-5 py-2.5 text-sm font-semibold text-white hover:bg-white/15 transition"
            >
              Sign In
            </Link>
            <Link
              href="/signup"
              className="inline-flex items-center gap-2 rounded-xl bg-gradient-to-r from-[#00AFC0] to-[#007C91] px-5 py-2.5 text-sm font-semibold text-white shadow-sm hover:opacity-95 transition"
            >
              Get Started <ArrowRight className="w-4 h-4" />
            </Link>
          </div>
        </section>
      </main>

      <footer className="border-t border-[#C5DCE8] bg-[#FFFFFF]/70 py-5 text-center text-xs text-[#40566F]">
        BriefReady AI · Team TRINETRA · Plan • Analyze • Deliver
      </footer>
    </div>
  );
}
