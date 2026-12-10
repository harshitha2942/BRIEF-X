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
      ? "stroke-[#10B981]"
      : score >= 50
        ? "stroke-[#06C8D8]"
        : "stroke-[#F59E0B]";

  const barBg =
    score >= 80 ? "bg-[#10B981]" : score >= 50 ? "bg-[#06C8D8]" : "bg-[#F59E0B]";

  if (compact) {
    return (
      <div className="space-y-1.5">
        <div className="flex items-center justify-between text-xs">
          <span className="text-[#60738F]">Completeness</span>
          <span className="font-semibold text-[#102449]">{score}%</span>
        </div>
        <div className="h-2 w-full rounded-full bg-[#E6F1FA] overflow-hidden">
          <div className={`h-full rounded-full transition-all ${barBg}`} style={{ width: `${score}%` }} />
        </div>
      </div>
    );
  }

  return (
    <div className="rounded-2xl border border-[#DCEAF5] bg-white p-5 shadow-[0_8px_24px_-12px_rgba(16,36,73,0.12)]">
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
                className="stroke-[#E6F1FA]"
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
            <span className="absolute text-lg font-bold text-[#102449]">{score}%</span>
          </div>

          <div>
            <div className="flex items-center gap-2 text-sm font-semibold text-[#102449]">
              <Calculator className="w-4 h-4 text-[#087E98]" />
              Deterministic Completeness Score
            </div>
            <p className="mt-1 text-xs text-[#60738F] max-w-xl leading-relaxed">
              {breakdown.formula_description}
            </p>
          </div>
        </div>

        <div className="grid grid-cols-2 sm:grid-cols-4 gap-2.5 text-center">
          <div className="rounded-xl bg-emerald-50 px-3 py-2 border border-emerald-200">
            <div className="text-base font-bold text-emerald-700">{breakdown.confirmed_count}</div>
            <div className="text-[11px] text-[#60738F]">Confirmed</div>
          </div>
          <div className="rounded-xl bg-amber-50 px-3 py-2 border border-amber-200">
            <div className="text-base font-bold text-amber-700">{breakdown.missing_count}</div>
            <div className="text-[11px] text-[#60738F]">Missing</div>
          </div>
          <div className="rounded-xl bg-cyan-50 px-3 py-2 border border-cyan-200">
            <div className="text-base font-bold text-[#087E98]">{breakdown.ambiguous_count}</div>
            <div className="text-[11px] text-[#60738F]">Unclear</div>
          </div>
          <div className="rounded-xl bg-red-50 px-3 py-2 border border-red-200">
            <div className="text-base font-bold text-red-700">{breakdown.conflicting_count}</div>
            <div className="text-[11px] text-[#60738F]">Conflicting</div>
          </div>
        </div>
      </div>

      {breakdown.penalties && Object.keys(breakdown.penalties).length > 0 && (
        <div className="mt-4 pt-3 border-t border-[#DCEAF5] flex flex-wrap gap-3 text-xs text-[#60738F]">
          <span>
            Base Coverage:{" "}
            <strong className="text-[#102449]">
              {breakdown.penalties.base_coverage_score ?? 0}%
            </strong>
          </span>
          <span>
            Open High-Priority Q Penalty:{" "}
            <strong className="text-amber-700">
              -{breakdown.penalties.open_high_priority_questions_penalty ?? 0} pts
            </strong>
          </span>
          <span>
            Pending Human Review Penalty:{" "}
            <strong className="text-[#087E98]">
              -{breakdown.penalties.pending_human_review_penalty ?? 0} pts
            </strong>
          </span>
          <span>
            Answered Qs:{" "}
            <strong className="text-emerald-700">{breakdown.answered_questions_count}</strong> /{" "}
            {breakdown.answered_questions_count + breakdown.open_questions_count}
          </span>
        </div>
      )}
    </div>
  );
});
