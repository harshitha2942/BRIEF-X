"use client";

import React from "react";
import { CheckCircle2, FileCheck2, FileText, Layers } from "lucide-react";

interface LandingBriefStack3DProps {
  stackRef?: React.RefObject<HTMLDivElement | null>;
}

/**
 * Purely presentational 3D floating stack of layered brief document cards
 * in Floral White (#FAF7EE) and Black Olive (#31372B).
 */
export function LandingBriefStack3D({ stackRef }: LandingBriefStack3DProps) {
  return (
    <div className="br-stack-stage relative mx-auto w-full max-w-[430px] h-[300px] sm:h-[340px] select-none">
      {/* Subtle grounded shadow beneath the floating 3D stack */}
      <div
        className="br-stack-floor-shadow pointer-events-none absolute inset-x-10 bottom-1 h-7 rounded-full bg-[#31372B]/15 blur-xl"
        aria-hidden="true"
      />

      <div ref={stackRef} className="br-stack-tilt relative h-full w-full">
        <div className="br-stack-float relative h-full w-full">
          {/* Layer 3 (Back): Black Olive Highlight Card */}
          <div
            className="br-doc-layer br-doc-back rounded-2xl border border-[#454C3E] bg-[#31372B] p-4 shadow-[0_18px_36px_-18px_rgba(49,55,43,0.34)]"
            aria-hidden="true"
          >
            <div className="flex items-center justify-between gap-2 pb-2.5 border-b border-[#FAF7EE]/15">
              <div className="flex items-center gap-2">
                <span className="inline-flex h-6 w-6 items-center justify-center rounded-lg bg-[#FAF7EE]/15 text-[#FAF7EE]">
                  <Layers className="w-3.5 h-3.5" />
                </span>
                <span className="text-[11px] font-semibold text-[#FAF7EE]">
                  Scope &amp; Proposal
                </span>
              </div>
              <span className="rounded-full bg-[#FAF7EE]/15 px-2 py-0.5 text-[10px] font-semibold text-[#FAF7EE]">
                PDF / DOCX
              </span>
            </div>
            <div className="mt-3 space-y-2">
              <div className="h-2 w-4/5 rounded-full bg-[#FAF7EE]/25" />
              <div className="h-2 w-3/5 rounded-full bg-[#FAF7EE]/15" />
              <div className="pt-2 grid grid-cols-2 gap-2">
                <div className="rounded-lg border border-[#FAF7EE]/15 bg-[#FAF7EE]/8 px-2.5 py-1.5">
                  <div className="h-1.5 w-10 rounded-full bg-[#FAF7EE]/40 mb-1" />
                  <div className="h-1.5 w-14 rounded-full bg-[#FAF7EE]/20" />
                </div>
                <div className="rounded-lg border border-[#FAF7EE]/15 bg-[#FAF7EE]/8 px-2.5 py-1.5">
                  <div className="h-1.5 w-8 rounded-full bg-[#FAF7EE]/35 mb-1" />
                  <div className="h-1.5 w-12 rounded-full bg-[#FAF7EE]/20" />
                </div>
              </div>
            </div>
          </div>

          {/* Layer 2 (Middle): Evidence & Validation Card */}
          <div
            className="br-doc-layer br-doc-mid rounded-2xl border border-[#D8D2BF] bg-[#FAF7EE] p-4 shadow-[0_20px_42px_-18px_rgba(49,55,43,0.2)]"
            aria-hidden="true"
          >
            <div className="flex items-center justify-between gap-2 pb-2.5 border-b border-[#E2DCCB]">
              <div className="flex items-center gap-2">
                <span className="inline-flex h-6 w-6 items-center justify-center rounded-lg bg-[#EFE9D8] text-[#31372B]">
                  <CheckCircle2 className="w-3.5 h-3.5" />
                </span>
                <span className="text-[11px] font-semibold text-[#31372B]">
                  Validation &amp; Evidence
                </span>
              </div>
              <span className="rounded-full border border-[#D6CFBC] bg-[#FFFFFF] px-2 py-0.5 text-[10px] font-semibold text-[#31372B]">
                Traceable
              </span>
            </div>
            <div className="mt-3 space-y-2.5">
              <div className="flex items-center gap-2">
                <span className="h-2 w-2 rounded-full bg-[#31372B]" />
                <div className="h-2 flex-1 rounded-full bg-[#E9E3D2]">
                  <div className="h-2 w-4/5 rounded-full bg-[#31372B]/80" />
                </div>
              </div>
              <div className="flex items-center gap-2">
                <span className="h-2 w-2 rounded-full bg-[#5E6556]" />
                <div className="h-2 flex-1 rounded-full bg-[#E9E3D2]">
                  <div className="h-2 w-3/5 rounded-full bg-[#5E6556]/65" />
                </div>
              </div>
              <div className="rounded-xl border border-[#E2DCCB] bg-[#FFFFFF] p-2.5">
                <div className="h-1.5 w-2/3 rounded-full bg-[#31372B]/25 mb-1.5" />
                <div className="h-1.5 w-1/2 rounded-full bg-[#5E6556]/25" />
              </div>
            </div>
          </div>

          {/* Layer 1 (Front): Structured Project Brief Card */}
          <div
            className="br-doc-layer br-doc-front rounded-2xl border border-[#D6CFBC] bg-[#FFFFFF] p-4 sm:p-5 shadow-[0_26px_54px_-20px_rgba(49,55,43,0.28)]"
            aria-label="Layered project brief preview"
          >
            <div className="flex items-center justify-between gap-2 pb-3 border-b border-[#E6E0D0]">
              <div className="flex items-center gap-2.5">
                <span className="inline-flex h-8 w-8 items-center justify-center rounded-xl bg-[#31372B] text-[#FAF7EE] shadow-sm">
                  <FileCheck2 className="w-4 h-4" />
                </span>
                <div>
                  <p className="text-xs font-bold text-[#31372B] leading-tight">
                    Structured Project Brief
                  </p>
                  <p className="text-[10px] text-[#5E6556]">Verified Scope &amp; Deliverables</p>
                </div>
              </div>
              <span className="inline-flex items-center gap-1 rounded-full border border-[#D6CFBC] bg-[#FAF7EE] px-2.5 py-0.5 text-[10px] font-semibold text-[#31372B]">
                <span className="h-1.5 w-1.5 rounded-full bg-[#31372B]" />
                Approved
              </span>
            </div>

            <div className="mt-3.5 space-y-2.5">
              <div className="rounded-xl border border-[#E6E0D0] bg-[#FAF7EE] p-2.5">
                <div className="flex items-center justify-between mb-1.5">
                  <span className="text-[10px] font-semibold text-[#31372B]">
                    Confirmed Requirements
                  </span>
                  <span className="text-[10px] font-semibold text-[#5E6556]">Source-Linked</span>
                </div>
                <div className="space-y-1.5">
                  <div className="h-1.5 w-11/12 rounded-full bg-[#D6CFBC]" />
                  <div className="h-1.5 w-4/5 rounded-full bg-[#E5DFCE]" />
                </div>
              </div>

              <div className="grid grid-cols-2 gap-2">
                <div className="rounded-xl border border-[#E6E0D0] bg-[#FFFFFF] p-2.5 shadow-xs">
                  <div className="flex items-center gap-1.5 mb-1">
                    <FileText className="w-3 h-3 text-[#31372B]" />
                    <span className="text-[10px] font-semibold text-[#31372B]">Brief Sections</span>
                  </div>
                  <div className="h-1.5 w-4/5 rounded-full bg-[#D6CFBC]" />
                </div>
                <div className="rounded-xl border border-[#E6E0D0] bg-[#FFFFFF] p-2.5 shadow-xs">
                  <div className="flex items-center gap-1.5 mb-1">
                    <CheckCircle2 className="w-3 h-3 text-[#31372B]" />
                    <span className="text-[10px] font-semibold text-[#31372B]">Clarifications</span>
                  </div>
                  <div className="h-1.5 w-3/4 rounded-full bg-[#31372B]/35" />
                </div>
              </div>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}
