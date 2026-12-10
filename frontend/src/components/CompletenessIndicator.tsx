import React from "react";
import { Calculator } from "lucide-react";
import type { CompletenessBreakdown } from "@/types/briefready";

export const CompletenessIndicator = React.memo(function CompletenessIndicator({
  breakdown,
  compact = false,
}: {
  breakdown: CompletenessBreakdown;
  compact?: boolean;
}) {
  const score = Math.round(breakdown.score ?? 0);
  const strokeCls =
    score >= 80
      ? "stroke-[#31372B]"
      : score >= 50
        ? "stroke-[#5E6556]"
        : "stroke-[#786644]";

  const barBg =
    score >= 80 ? "bg-[#31372B]" : score >= 50 ? "bg-[#5E6556]" : "bg-[#786644]";

  if (compact) {
    return (
      <div className="space-y-1.5">
        <div className="flex items-center justify-between text-xs">
          <span className="text-[#5E6556]">Completeness</span>
          <span className="font-semibold text-[#31372B]">{score}%</span>
        </div>
        <div className="h-2 w-full rounded-full bg-[#E8E2D2] overflow-hidden">
          <div className={`h-full rounded-full transition-all ${barBg}`} style={{ width: `${score}%` }} />
        </div>
      </div>
    );
  }

  return (
    <div className="rounded-2xl border border-[#E2DCCB] bg-[#FFFFFF] p-5 shadow-[0_8px_24px_-12px_rgba(49,55,43,0.1)]">
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div className="flex items-center gap-4">
          <div className="relative flex h-20 w-20 items-center justify-center shrink-0">
            <svg className="h-20 w-20 -rotate-90" viewBox="0 0 80 80">
              <circle
                cx="40"
                cy="40"
                r="34"
                strokeWidth="7"
                fill="transparent"
                className="stroke-[#E8E2D2]"
              />
              <circle
                cx="40"
                cy="40"
                r="34"
                strokeWidth="7"
                fill="transparent"
                strokeLinecap="round"
                strokeDasharray={2 * Math.PI * 34}
                strokeDashoffset={2 * Math.PI * 34 * (1 - score / 100)}
                className={`${strokeCls} transition-all duration-500`}
              />
            </svg>
            <span className="absolute text-lg font-bold text-[#31372B]">{score}%</span>
          </div>

          <div>
            <div className="flex items-center gap-2 text-sm font-semibold text-[#31372B]">
              <Calculator className="w-4 h-4 text-[#31372B]" />
              Deterministic Completeness Score
            </div>
            <p className="mt-1 text-xs text-[#5E6556] max-w-xl leading-relaxed">
              {breakdown.formula_description}
            </p>
          </div>
        </div>

        <div className="grid grid-cols-2 sm:grid-cols-4 gap-2.5 text-center">
          <div className="rounded-xl bg-[#EAEBE0] px-3 py-2 border border-[#C1C6B0]">
            <div className="text-base font-bold text-[#28301F]">{breakdown.confirmed_count}</div>
            <div className="text-[11px] text-[#5E6556]">Confirmed</div>
          </div>
          <div className="rounded-xl bg-[#F4EFE0] px-3 py-2 border border-[#DCD0B2]">
            <div className="text-base font-bold text-[#5C4E32]">{breakdown.missing_count}</div>
            <div className="text-[11px] text-[#5E6556]">Missing</div>
          </div>
          <div className="rounded-xl bg-[#ECE9DF] px-3 py-2 border border-[#CEC9B6]">
            <div className="text-base font-bold text-[#31372B]">{breakdown.ambiguous_count}</div>
            <div className="text-[11px] text-[#5E6556]">Unclear</div>
          </div>
          <div className="rounded-xl bg-[#F3EAE6] px-3 py-2 border border-[#DEC3BA]">
            <div className="text-base font-bold text-[#693A32]">{breakdown.conflicting_count}</div>
            <div className="text-[11px] text-[#5E6556]">Conflicting</div>
          </div>
        </div>
      </div>

      {breakdown.penalties && Object.keys(breakdown.penalties).length > 0 && (
        <div className="mt-4 pt-3 border-t border-[#E2DCCB] flex flex-wrap gap-3 text-xs text-[#5E6556]">
          <span>
            Base Coverage:{" "}
            <strong className="text-[#31372B]">
              {breakdown.penalties.base_coverage_score ?? 0}%
            </strong>
          </span>
          <span>
            Open High-Priority Q Penalty:{" "}
            <strong className="text-[#5C4E32]">
              -{breakdown.penalties.open_high_priority_questions_penalty ?? 0} pts
            </strong>
          </span>
          <span>
            Pending Human Review Penalty:{" "}
            <strong className="text-[#31372B]">
              -{breakdown.penalties.pending_human_review_penalty ?? 0} pts
            </strong>
          </span>
          <span>
            Answered Qs:{" "}
            <strong className="text-[#28301F]">{breakdown.answered_questions_count}</strong> /{" "}
            {breakdown.answered_questions_count + breakdown.open_questions_count}
          </span>
        </div>
      )}
    </div>
  );
});
