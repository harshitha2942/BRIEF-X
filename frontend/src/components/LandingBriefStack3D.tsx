"use client";

import React from "react";
import { CheckCircle2, FileCheck2, FileText, Layers } from "lucide-react";

interface LandingBriefStack3DProps {
  stackRef?: React.RefObject<HTMLDivElement | null>;
}

/**
 * Purely presentational 3D floating stack of layered brief document cards
 * using the existing BriefReady navy, teal, light-blue, and white palette.
 */
export function LandingBriefStack3D({ stackRef }: LandingBriefStack3DProps) {
  return (
    <div className="br-stack-stage relative mx-auto w-full max-w-[430px] h-[300px] sm:h-[340px] select-none">
      {/* Subtle grounded shadow beneath the floating 3D stack */}
      <div
        className="br-stack-floor-shadow pointer-events-none absolute inset-x-10 bottom-1 h-7 rounded-full bg-[#102746]/15 blur-xl"
        aria-hidden="true"
      />

      <div ref={stackRef} className="br-stack-tilt relative h-full w-full">
        <div className="br-stack-float relative h-full w-full">
          {/* Layer 3 (Back): Scope & Proposal Card */}
          <div
            className="br-doc-layer br-doc-back rounded-2xl border border-[#C5DCE8] bg-[#FFFFFF]/85 p-4 backdrop-blur-md shadow-[0_18px_36px_-18px_rgba(16,39,70,0.22)]"
            aria-hidden="true"
          >
            <div className="flex items-center justify-between gap-2 pb-2.5 border-b border-[#DCEAF5]">
              <div className="flex items-center gap-2">
                <span className="inline-flex h-6 w-6 items-center justify-center rounded-lg bg-[#E0F1F7] text-[#008C9E]">
                  <Layers className="w-3.5 h-3.5" />
                </span>
                <span className="text-[11px] font-semibold text-[#102746]">Scope &amp; Proposal</span>
              </div>
              <span className="rounded-full bg-[#E0F1F7] px-2 py-0.5 text-[10px] font-semibold text-[#008C9E]">
                PDF / DOCX
              </span>
            </div>
            <div className="mt-3 space-y-2">
              <div className="h-2 w-4/5 rounded-full bg-[#DCEAF5]" />
              <div className="h-2 w-3/5 rounded-full bg-[#E8F2FA]" />
              <div className="pt-2 grid grid-cols-2 gap-2">
                <div className="rounded-lg border border-[#DCEAF5] bg-[#F1F7FF] px-2.5 py-1.5">
                  <div className="h-1.5 w-10 rounded-full bg-[#008C9E]/45 mb-1" />
                  <div className="h-1.5 w-14 rounded-full bg-[#C5DCE8]" />
                </div>
                <div className="rounded-lg border border-[#DCEAF5] bg-[#F1F7FF] px-2.5 py-1.5">
                  <div className="h-1.5 w-8 rounded-full bg-[#102746]/25 mb-1" />
                  <div className="h-1.5 w-12 rounded-full bg-[#C5DCE8]" />
                </div>
              </div>
            </div>
          </div>

          {/* Layer 2 (Middle): Evidence & Validation Card */}
          <div
            className="br-doc-layer br-doc-mid rounded-2xl border border-[#C5DCE8] bg-[#FFFFFF]/92 p-4 backdrop-blur-md shadow-[0_20px_42px_-18px_rgba(16,39,70,0.22)]"
            aria-hidden="true"
          >
            <div className="flex items-center justify-between gap-2 pb-2.5 border-b border-[#DCEAF5]">
              <div className="flex items-center gap-2">
                <span className="inline-flex h-6 w-6 items-center justify-center rounded-lg bg-[#E8F2FA] text-[#008C9E]">
                  <CheckCircle2 className="w-3.5 h-3.5" />
                </span>
                <span className="text-[11px] font-semibold text-[#102746]">
                  Validation &amp; Evidence
                </span>
              </div>
              <span className="rounded-full border border-[#C5DCE8] bg-[#F1F7FF] px-2 py-0.5 text-[10px] font-semibold text-[#102746]">
                Traceable
              </span>
            </div>
            <div className="mt-3 space-y-2.5">
              <div className="flex items-center gap-2">
                <span className="h-2 w-2 rounded-full bg-[#00AFC0]" />
                <div className="h-2 flex-1 rounded-full bg-[#E8F2FA]">
                  <div className="h-2 w-4/5 rounded-full bg-[#008C9E]/75" />
                </div>
              </div>
              <div className="flex items-center gap-2">
                <span className="h-2 w-2 rounded-full bg-[#008C9E]" />
                <div className="h-2 flex-1 rounded-full bg-[#E8F2FA]">
                  <div className="h-2 w-3/5 rounded-full bg-[#00AFC0]/65" />
                </div>
              </div>
              <div className="rounded-xl border border-[#DCEAF5] bg-[#F1F7FF] p-2.5">
                <div className="h-1.5 w-2/3 rounded-full bg-[#102746]/20 mb-1.5" />
                <div className="h-1.5 w-1/2 rounded-full bg-[#40566F]/25" />
              </div>
            </div>
          </div>

          {/* Layer 1 (Front): Structured Project Brief Card */}
          <div
            className="br-doc-layer br-doc-front rounded-2xl border border-[#BBD6E6] bg-[#FFFFFF] p-4 sm:p-5 shadow-[0_26px_54px_-20px_rgba(16,39,70,0.3)]"
            aria-label="Layered project brief preview"
          >
            <div className="flex items-center justify-between gap-2 pb-3 border-b border-[#DCEAF5]">
              <div className="flex items-center gap-2.5">
                <span className="inline-flex h-8 w-8 items-center justify-center rounded-xl bg-gradient-to-br from-[#00AFC0] to-[#007C91] text-white shadow-sm">
                  <FileCheck2 className="w-4 h-4" />
                </span>
                <div>
                  <p className="text-xs font-bold text-[#102746] leading-tight">
                    Structured Project Brief
                  </p>
                  <p className="text-[10px] text-[#40566F]">Verified Scope &amp; Deliverables</p>
                </div>
              </div>
              <span className="inline-flex items-center gap-1 rounded-full border border-[#C5DCE8] bg-[#E0F1F7] px-2.5 py-0.5 text-[10px] font-semibold text-[#007C91]">
                <span className="h-1.5 w-1.5 rounded-full bg-[#008C9E]" />
                Approved
              </span>
            </div>

            <div className="mt-3.5 space-y-2.5">
              <div className="rounded-xl border border-[#DCEAF5] bg-[#F1F7FF]/90 p-2.5">
                <div className="flex items-center justify-between mb-1.5">
                  <span className="text-[10px] font-semibold text-[#102746]">
                    Confirmed Requirements
                  </span>
                  <span className="text-[10px] font-semibold text-[#008C9E]">Source-Linked</span>
                </div>
                <div className="space-y-1.5">
                  <div className="h-1.5 w-11/12 rounded-full bg-[#C5DCE8]" />
                  <div className="h-1.5 w-4/5 rounded-full bg-[#DCEAF5]" />
                </div>
              </div>

              <div className="grid grid-cols-2 gap-2">
                <div className="rounded-xl border border-[#DCEAF5] bg-[#FFFFFF] p-2.5 shadow-xs">
                  <div className="flex items-center gap-1.5 mb-1">
                    <FileText className="w-3 h-3 text-[#008C9E]" />
                    <span className="text-[10px] font-semibold text-[#102746]">Brief Sections</span>
                  </div>
                  <div className="h-1.5 w-4/5 rounded-full bg-[#C5DCE8]" />
                </div>
                <div className="rounded-xl border border-[#DCEAF5] bg-[#FFFFFF] p-2.5 shadow-xs">
                  <div className="flex items-center gap-1.5 mb-1">
                    <CheckCircle2 className="w-3 h-3 text-[#008C9E]" />
                    <span className="text-[10px] font-semibold text-[#102746]">Clarifications</span>
                  </div>
                  <div className="h-1.5 w-3/4 rounded-full bg-[#00AFC0]/45" />
                </div>
              </div>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}
