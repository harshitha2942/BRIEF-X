"use client";

import React, { useState } from "react";
import {
  AlertTriangle,
  CheckCircle2,
  FileDown,
  GitCompare,
  Globe,
  HelpCircle,
  Layers,
  ShieldAlert,
  ShieldCheck,
  Sparkles,
} from "lucide-react";

type ShowcaseTab = "analysis" | "portal" | "scope";

export function LandingProductShowcase() {
  const [tab, setTab] = useState<ShowcaseTab>("analysis");

  return (
    <div className="rounded-3xl border border-[#C5DCE8] bg-[#FFFFFF] shadow-[0_22px_50px_-22px_rgba(16,39,70,0.22)] overflow-hidden">
      {/* Window Header */}
      <div className="bg-[#071B35] text-white px-5 py-3.5 flex flex-wrap items-center justify-between gap-3 border-b border-white/10">
        <div className="flex items-center gap-2">
          <span className="h-2.5 w-2.5 rounded-full bg-red-400/85" />
          <span className="h-2.5 w-2.5 rounded-full bg-amber-400/85" />
          <span className="h-2.5 w-2.5 rounded-full bg-emerald-400/85" />
          <span className="ml-2 font-mono text-xs text-cyan-200/80">
            app.briefready.ai / projects / healthcare-booking
          </span>
        </div>

        <div className="flex flex-wrap gap-1.5 text-xs">
          <button
            type="button"
            onClick={() => setTab("analysis")}
            className={`rounded-lg px-3 py-1 font-medium transition ${
              tab === "analysis"
                ? "bg-[#00AFC0] text-[#071B35] font-semibold"
                : "bg-white/10 text-slate-200 hover:bg-white/15"
            }`}
          >
            1. AI &amp; Evidence Audit
          </button>
          <button
            type="button"
            onClick={() => setTab("portal")}
            className={`rounded-lg px-3 py-1 font-medium transition ${
              tab === "portal"
                ? "bg-[#00AFC0] text-[#071B35] font-semibold"
                : "bg-white/10 text-slate-200 hover:bg-white/15"
            }`}
          >
            2. Client Portal
          </button>
          <button
            type="button"
            onClick={() => setTab("scope")}
            className={`rounded-lg px-3 py-1 font-medium transition ${
              tab === "scope"
                ? "bg-[#00AFC0] text-[#071B35] font-semibold"
                : "bg-white/10 text-slate-200 hover:bg-white/15"
            }`}
          >
            3. Scope &amp; Exports
          </button>
        </div>
      </div>

      {/* Showcase Canvas */}
      <div className="p-5 sm:p-7 bg-[#F6FAFD]">
        {tab === "analysis" && (
          <div className="grid grid-cols-1 lg:grid-cols-12 gap-5">
            {/* Left Source Panel */}
            <div className="lg:col-span-5 rounded-2xl border border-[#C5DCE8] bg-[#FFFFFF] p-4 space-y-3">
              <div className="flex items-center justify-between gap-2">
                <span className="text-xs font-bold uppercase tracking-wider text-[#008C9E]">
                  Original Client Request
                </span>
                <span className="inline-flex items-center gap-1 rounded-full bg-[#E0F1F7] border border-[#C5DCE8] px-2.5 py-0.5 text-[11px] font-semibold text-[#102746]">
                  <Globe className="w-3 h-3 text-[#008C9E]" /> EN + TA (91%)
                </span>
              </div>
              <p className="text-xs sm:text-sm text-[#40566F] leading-relaxed bg-[#F8FBFF] rounded-xl p-3.5 border border-[#DCEAF5]">
                &ldquo;Need a{" "}
                <mark className="bg-[#CBEAF0] text-[#102746] px-1 rounded font-medium">
                  patient appointment booking web app with mobile login
                </mark>
                ,{" "}
                <mark className="bg-amber-100 text-amber-900 px-1 rounded font-medium">
                  online payment
                </mark>
                , and fast delivery.&rdquo;
              </p>
              <div className="rounded-xl border border-[#C5DCE8] bg-[#E8F2FA]/60 p-3 flex items-center justify-between text-xs">
                <span className="font-semibold text-[#102746]">Deterministic Completeness</span>
                <span className="font-mono font-bold text-[#008C9E] text-sm">64.0%</span>
              </div>
            </div>

            {/* Right Extracted Classifications */}
            <div className="lg:col-span-7 space-y-2.5">
              <div className="rounded-2xl border border-[#C5DCE8] bg-[#FFFFFF] p-3.5 flex flex-col sm:flex-row sm:items-center justify-between gap-2">
                <div className="space-y-1">
                  <div className="flex flex-wrap items-center gap-2">
                    <span className="font-mono text-[11px] font-bold text-[#008C9E]">REQ-001</span>
                    <span className="inline-flex items-center gap-1 rounded-full bg-emerald-50 border border-emerald-200 px-2 py-0.5 text-[11px] font-semibold text-emerald-700">
                      <CheckCircle2 className="w-3 h-3" /> Confirmed
                    </span>
                    <span className="rounded-md bg-emerald-50 border border-emerald-200 px-2 py-0.5 text-[10px] font-semibold text-emerald-700">
                      Span Verified
                    </span>
                  </div>
                  <div className="text-sm font-semibold text-[#102746]">Patient Booking &amp; Mobile Login</div>
                </div>
                <span className="text-xs font-medium text-[#40566F] shrink-0">AI Conf: 94%</span>
              </div>

              <div className="rounded-2xl border border-[#C5DCE8] bg-[#FFFFFF] p-3.5 flex flex-col sm:flex-row sm:items-center justify-between gap-2">
                <div className="space-y-1">
                  <div className="flex flex-wrap items-center gap-2">
                    <span className="font-mono text-[11px] font-bold text-[#008C9E]">REQ-002</span>
                    <span className="inline-flex items-center gap-1 rounded-full bg-cyan-50 border border-cyan-200 px-2 py-0.5 text-[11px] font-semibold text-[#008C9E]">
                      <AlertTriangle className="w-3 h-3" /> Unclear
                    </span>
                  </div>
                  <div className="text-sm font-semibold text-[#102746]">Payment Gateway &amp; Refund Rules</div>
                </div>
                <span className="text-xs text-[#40566F] shrink-0">Clarification Q1 linked</span>
              </div>

              <div className="rounded-2xl border border-[#C5DCE8] bg-[#FFFFFF] p-3.5 flex flex-col sm:flex-row sm:items-center justify-between gap-2">
                <div className="space-y-1">
                  <div className="flex flex-wrap items-center gap-2">
                    <span className="font-mono text-[11px] font-bold text-[#008C9E]">REQ-003</span>
                    <span className="inline-flex items-center gap-1 rounded-full bg-amber-50 border border-amber-200 px-2 py-0.5 text-[11px] font-semibold text-amber-700">
                      <HelpCircle className="w-3 h-3" /> Missing
                    </span>
                  </div>
                  <div className="text-sm font-semibold text-[#102746]">Target Launch Date &amp; Doctor Admin Roles</div>
                </div>
                <span className="text-xs text-amber-700 font-medium shrink-0">Flagged Gap</span>
              </div>
            </div>
          </div>
        )}

        {tab === "portal" && (
          <div className="grid grid-cols-1 md:grid-cols-2 gap-5">
            <div className="rounded-2xl border border-[#C5DCE8] bg-[#FFFFFF] p-5 space-y-3">
              <div className="flex items-center justify-between">
                <span className="text-xs font-bold uppercase tracking-wider text-[#008C9E]">
                  Tokenized Client Portal
                </span>
                <span className="rounded-full bg-emerald-50 border border-emerald-200 px-2.5 py-0.5 text-[11px] font-semibold text-emerald-700">
                  No Login Required
                </span>
              </div>
              <div className="rounded-xl bg-[#F8FBFF] border border-[#C5DCE8] p-3 text-xs space-y-1.5">
                <div className="font-semibold text-[#102746]">Q1 (HIGH): Which payment methods are required?</div>
                <div className="rounded-lg bg-white border border-[#C5DCE8] px-3 py-2 text-[#102746]">
                  Client Answer: &ldquo;Support Razorpay UPI and credit/debit cards in INR.&rdquo;
                </div>
              </div>
              <div className="flex items-center gap-2 text-xs text-[#008C9E] font-semibold">
                <ShieldCheck className="w-4 h-4" />
                SHA-256 Token Hashed · Expires in 72h · Revocable anytime
              </div>
            </div>

            <div className="rounded-2xl border border-[#C5DCE8] bg-[#FFFFFF] p-5 space-y-3">
              <span className="text-xs font-bold uppercase tracking-wider text-[#008C9E]">
                Automatic Revalidation Result
              </span>
              <div className="flex items-baseline justify-between bg-[#E0F1F7]/70 rounded-xl p-3 border border-[#C5DCE8]">
                <span className="text-xs font-semibold text-[#102746]">Completeness Score</span>
                <span className="font-mono font-bold text-[#008C9E]">64.0% → 91.5%</span>
              </div>
              <ul className="text-xs text-[#40566F] space-y-1.5">
                <li className="flex items-center gap-2">
                  <CheckCircle2 className="w-3.5 h-3.5 text-emerald-600 shrink-0" />
                  REQ-002 updated to Confirmed with Client Clarification evidence
                </li>
                <li className="flex items-center gap-2">
                  <ShieldAlert className="w-3.5 h-3.5 text-amber-600 shrink-0" />
                  Mandatory owner human review enforced before brief lock
                </li>
              </ul>
            </div>
          </div>
        )}

        {tab === "scope" && (
          <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
            <div className="rounded-2xl border border-[#C5DCE8] bg-[#FFFFFF] p-4 space-y-2">
              <div className="flex items-center gap-1.5 text-xs font-bold text-[#008C9E]">
                <Layers className="w-4 h-4" /> Scope Boundaries
              </div>
              <div className="text-xs text-[#40566F] space-y-1">
                <div><strong className="text-emerald-700">Included:</strong> Mobile Login, Booking, Razorpay</div>
                <div><strong className="text-red-700">Excluded:</strong> Insurance Billing Integration</div>
                <div><strong className="text-amber-700">AI Suggested:</strong> SMS Appointment Reminders</div>
              </div>
            </div>

            <div className="rounded-2xl border border-[#C5DCE8] bg-[#FFFFFF] p-4 space-y-2">
              <div className="flex items-center gap-1.5 text-xs font-bold text-[#008C9E]">
                <GitCompare className="w-4 h-4" /> Impact &amp; Version Diff
              </div>
              <div className="text-xs text-[#40566F] space-y-1">
                <div><strong className="text-[#102746]">v1 → v2:</strong> &ldquo;5 pages&rdquo; → &ldquo;10 pages&rdquo;</div>
                <div>Impacts Brief §3–4, Scope &amp; Proposal</div>
                <div className="text-amber-700 font-semibold">Effort: Requires human estimation</div>
              </div>
            </div>

            <div className="rounded-2xl border border-[#C5DCE8] bg-[#FFFFFF] p-4 space-y-2">
              <div className="flex items-center gap-1.5 text-xs font-bold text-[#008C9E]">
                <FileDown className="w-4 h-4" /> Client Deliverables
              </div>
              <div className="text-xs text-[#40566F] space-y-1.5">
                <div>13-Section Brief (PDF + DOCX)</div>
                <div>15-Section Proposal (PDF + DOCX)</div>
                <div className="inline-flex items-center gap-1 text-[#008C9E] font-semibold">
                  <Sparkles className="w-3.5 h-3.5" /> English, Hindi, Tamil &amp; Telugu TTF PDFs
                </div>
              </div>
            </div>
          </div>
        )}
      </div>
    </div>
  );
}
