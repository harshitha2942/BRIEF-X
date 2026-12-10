"use client";

import React, { useState } from "react";
import { Check, Save, SkipForward } from "lucide-react";
import type { Question } from "@/types/briefready";
import { PriorityBadge, QuestionStatusBadge } from "@/components/StatusBadge";

interface QuestionCardProps {
  question: Question;
  onSubmitAnswer: (questionId: string, answer: string, skip: boolean) => Promise<void>;
}

export const QuestionCard = React.memo(function QuestionCard({ question, onSubmitAnswer }: QuestionCardProps) {
  const [answer, setAnswer] = useState(question.user_answer || "");
  const [saving, setSaving] = useState(false);
  const [showEnglish, setShowEnglish] = useState(false);
  const lang = (question.preferred_language || "en").toUpperCase();
  const hasEnVersion = Boolean(question.question_text_en && question.question_text_en !== question.question_text);

  const handleSave = async () => {
    if (!answer.trim()) return;
    setSaving(true);
    try {
      await onSubmitAnswer(question.id, answer.trim(), false);
    } finally {
      setSaving(false);
    }
  };

  const handleSkip = async () => {
    setSaving(true);
    try {
      await onSubmitAnswer(question.id, answer.trim(), true);
    } finally {
      setSaving(false);
    }
  };

  return (
    <div className="rounded-2xl border border-[#DCEAF5] bg-white p-5 shadow-[0_6px_20px_-10px_rgba(16,36,73,0.1)] space-y-3">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <div className="flex flex-wrap items-center gap-2">
          <PriorityBadge priority={question.priority} />
          <QuestionStatusBadge status={question.status} />
          {question.related_requirement_code && (
            <span className="font-mono text-xs font-semibold text-[#087E98] bg-[#E6FAFC] border border-[#BDEFF5] px-2 py-0.5 rounded-md">
              {question.related_requirement_code}
            </span>
          )}
          {question.impact_dimensions.map((dim) => (
            <span
              key={dim}
              className="text-[11px] capitalize text-[#60738F] bg-[#F1F7FF] border border-[#DCEAF5] px-2 py-0.5 rounded-md"
            >
              {dim} impact
            </span>
          ))}
        </div>
      </div>

      <div>
        <div className="flex flex-wrap items-start justify-between gap-2">
          <h3 className="text-base font-semibold text-[#102449]">
            {showEnglish && question.question_text_en ? question.question_text_en : question.question_text}
          </h3>
          {hasEnVersion && (
            <button
              type="button"
              onClick={() => setShowEnglish((v) => !v)}
              className="shrink-0 rounded-lg border border-[#DCEAF5] bg-[#F8FBFF] px-2.5 py-1 text-[11px] font-semibold text-[#087E98] hover:border-[#06C8D8]"
            >
              {showEnglish ? `Original (${lang})` : "View English"}
            </button>
          )}
        </div>
        <p className="mt-1 text-xs text-[#60738F] leading-relaxed">{question.explanation}</p>
      </div>

      {question.suggested_options.length > 0 && (
        <div className="flex flex-wrap gap-2">
          {question.suggested_options.map((opt) => (
            <button
              key={opt}
              type="button"
              onClick={() => setAnswer(opt)}
              className={`rounded-lg border px-2.5 py-1 text-xs font-medium transition ${answer === opt
                ? "border-[#06C8D8] bg-[#E6FAFC] text-[#087E98]"
                : "border-[#DCEAF5] bg-[#F8FBFF] text-[#60738F] hover:border-[#06C8D8] hover:text-[#102449]"
                }`}
            >
              {opt}
            </button>
          ))}
        </div>
      )}

      <div className="space-y-2.5 pt-1">
        <textarea
          value={answer}
          onChange={(e) => setAnswer(e.target.value)}
          rows={2}
          placeholder="Enter client decision or clarification answer..."
          className="w-full rounded-xl border border-[#DCEAF5] bg-[#F8FBFF] px-3.5 py-2.5 text-sm text-[#102449] placeholder-[#60738F]/60 focus:border-[#06C8D8] focus:outline-none"
        />

        <div className="flex flex-wrap items-center justify-between gap-2">
          <div className="text-xs text-[#60738F]">
            {question.status === "RESOLVED" && (
              <span className="inline-flex items-center gap-1 font-medium text-[#10B981]">
                <Check className="w-3.5 h-3.5" /> Validated into requirement scope
              </span>
            )}
          </div>
          <div className="flex items-center gap-2">
            {question.priority !== "CRITICAL" && (
              <button
                type="button"
                disabled={saving}
                onClick={handleSkip}
                className="inline-flex items-center gap-1.5 rounded-xl border border-[#DCEAF5] bg-white px-3 py-1.5 text-xs font-medium text-[#60738F] hover:bg-[#F1F7FF] hover:text-[#102449] transition disabled:opacity-50"
              >
                <SkipForward className="w-3.5 h-3.5" /> Skip Optional
              </button>
            )}
            <button
              type="button"
              disabled={saving || !answer.trim()}
              onClick={handleSave}
              className="inline-flex items-center gap-1.5 rounded-xl bg-gradient-to-r from-[#06C8D8] to-[#087E98] px-4 py-1.5 text-xs font-semibold text-white hover:opacity-95 transition disabled:opacity-50"
            >
              <Save className="w-3.5 h-3.5" />{" "}
              {question.status === "ANSWERED" || question.status === "RESOLVED"
                ? "Update Answer"
                : "Save Answer"}
            </button>
          </div>
        </div>
      </div>
    </div>
  );
});
