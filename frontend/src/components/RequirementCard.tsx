"use client";

import React, { useState } from "react";
import {
  Check,
  ChevronDown,
  ChevronUp,
  Edit3,
  Flag,
  Globe,
  MessageSquare,
  Save,
  X,
} from "lucide-react";
import type { Requirement, RequirementStatus, ReviewerCommentItem } from "@/types/briefready";
import { EvidenceViewer } from "@/components/EvidenceViewer";
import { RequirementStatusBadge, ReviewStatusBadge } from "@/components/StatusBadge";

interface RequirementCardProps {
  requirement: Requirement;
  rawRequest?: string;
  comments?: ReviewerCommentItem[];
  onAddComment?: (requirementId: string, commentText: string, sourceQuote?: string) => Promise<void>;
  onToggleComment?: (commentId: string, nextStatus: "OPEN" | "RESOLVED") => Promise<void>;
  onUpdate: (
    requirementId: string,
    payload: {
      title?: string;
      description?: string;
      status?: RequirementStatus;
      human_review_status?: string;
      decision_note?: string;
    }
  ) => Promise<void>;
}

export const RequirementCard = React.memo(function RequirementCard({
  requirement,
  rawRequest,
  comments = [],
  onAddComment,
  onToggleComment,
  onUpdate,
}: RequirementCardProps) {
  const [expanded, setExpanded] = useState(false);
  const [editing, setEditing] = useState(false);
  const [title, setTitle] = useState(requirement.title);
  const [description, setDescription] = useState(requirement.description);
  const [status, setStatus] = useState<RequirementStatus>(requirement.status);
  const [note, setNote] = useState("");
  const [saving, setSaving] = useState(false);
  const [langMode, setLangMode] = useState<"en" | "orig">("en");
  const [commentText, setCommentText] = useState("");
  const [addingComment, setAddingComment] = useState(false);

  const confidencePct = Math.round(requirement.confidence_score * 100);
  const langPct = Math.round((requirement.language_confidence ?? 1) * 100);
  const origLang = (requirement.original_language || "en").toUpperCase();
  const hasOriginalTranslation = Boolean(requirement.original_text && origLang !== "EN");
  const evidenceVerified = Boolean(requirement.source_span) || (requirement.source_evidence || "").startsWith("Client Clarification:");

  const handleSubmitComment = async () => {
    if (!onAddComment || !commentText.trim()) return;
    setAddingComment(true);
    try {
      await onAddComment(requirement.id, commentText.trim(), requirement.source_evidence || undefined);
      setCommentText("");
    } finally {
      setAddingComment(false);
    }
  };

  const handleSaveEdit = async () => {
    setSaving(true);
    try {
      await onUpdate(requirement.id, {
        title,
        description,
        status,
        decision_note: note || "Edited during requirement review",
      });
      setEditing(false);
      setNote("");
    } finally {
      setSaving(false);
    }
  };

  const handleDecision = async (decision: "APPROVED" | "REJECTED") => {
    setSaving(true);
    try {
      await onUpdate(requirement.id, {
        human_review_status: decision,
        decision_note: `Marked as ${decision} in review dashboard`,
      });
    } finally {
      setSaving(false);
    }
  };

  return (
    <div className="rounded-2xl border border-[#DCEAF5] bg-white p-5 shadow-[0_6px_20px_-10px_rgba(16,36,73,0.1)] space-y-3">
      <div className="flex flex-col sm:flex-row sm:items-start justify-between gap-3">
        <div className="space-y-1.5 min-w-0">
          <div className="flex flex-wrap items-center gap-2">
            <span className="font-mono text-xs font-semibold text-[#087E98] bg-[#E6FAFC] border border-[#BDEFF5] px-2 py-0.5 rounded-md">
              {requirement.code}
            </span>
            <RequirementStatusBadge status={requirement.status} />
            <span className="text-[11px] uppercase tracking-wider text-[#60738F] bg-[#F1F7FF] border border-[#DCEAF5] px-2 py-0.5 rounded-md">
              {requirement.category.replace("_", " ")}
            </span>
            <ReviewStatusBadge status={requirement.human_review_status} />
            <span className="inline-flex items-center gap-1 text-[11px] font-medium text-[#087E98] bg-[#E6FAFC] border border-[#BDEFF5] px-2 py-0.5 rounded-md">
              <Globe className="w-3 h-3" /> {origLang} ({langPct}%)
            </span>
            <span className="text-[11px] font-medium text-[#60738F] bg-slate-50 border border-[#DCEAF5] px-2 py-0.5 rounded-md">
              AI: {confidencePct}%
            </span>
            <span
              className={`text-[11px] font-semibold px-2 py-0.5 rounded-md border ${
                evidenceVerified
                  ? "bg-emerald-50 text-emerald-700 border-emerald-200"
                  : "bg-amber-50 text-amber-700 border-amber-200"
              }`}
            >
              {evidenceVerified ? "Span Verified" : "Unverified Span"}
            </span>
            {requirement.needs_human_review && requirement.human_review_status !== "APPROVED" && (
              <span className="inline-flex items-center gap-1 text-[11px] font-semibold text-amber-700 bg-amber-50 border border-amber-200 px-2 py-0.5 rounded-md">
                <Flag className="w-3 h-3" /> Needs Human Review
              </span>
            )}
          </div>

          {!editing ? (
            <>
              <div className="flex flex-wrap items-center justify-between gap-2">
                <h3 className="text-base font-semibold text-[#102449]">{requirement.title}</h3>
                {hasOriginalTranslation && (
                  <div className="inline-flex rounded-lg border border-[#DCEAF5] bg-[#F8FBFF] p-0.5 text-[11px]">
                    <button
                      type="button"
                      onClick={() => setLangMode("en")}
                      className={`rounded-md px-2 py-0.5 font-medium transition ${
                        langMode === "en" ? "bg-[#087E98] text-white" : "text-[#60738F]"
                      }`}
                    >
                      English
                    </button>
                    <button
                      type="button"
                      onClick={() => setLangMode("orig")}
                      className={`rounded-md px-2 py-0.5 font-medium transition ${
                        langMode === "orig" ? "bg-[#087E98] text-white" : "text-[#60738F]"
                      }`}
                    >
                      Original ({origLang})
                    </button>
                  </div>
                )}
              </div>
              <p className="text-sm text-[#60738F] leading-relaxed">
                {langMode === "orig" && requirement.original_text
                  ? requirement.original_text
                  : requirement.english_interpretation || requirement.description}
              </p>
            </>
          ) : (
            <div className="space-y-2.5 pt-1">
              <input
                value={title}
                onChange={(e) => setTitle(e.target.value)}
                className="w-full rounded-xl border border-[#DCEAF5] bg-[#F8FBFF] px-3 py-2 text-sm text-[#102449] focus:border-[#06C8D8] focus:outline-none"
                placeholder="Requirement title"
              />
              <textarea
                value={description}
                onChange={(e) => setDescription(e.target.value)}
                rows={3}
                className="w-full rounded-xl border border-[#DCEAF5] bg-[#F8FBFF] px-3 py-2 text-sm text-[#102449] focus:border-[#06C8D8] focus:outline-none"
                placeholder="Requirement description"
              />
              <div className="grid grid-cols-1 sm:grid-cols-2 gap-2.5">
                <select
                  value={status}
                  onChange={(e) => setStatus(e.target.value as RequirementStatus)}
                  className="rounded-xl border border-[#DCEAF5] bg-[#F8FBFF] px-3 py-2 text-sm text-[#102449] focus:border-[#06C8D8] focus:outline-none"
                >
                  <option value="CONFIRMED">CONFIRMED</option>
                  <option value="MISSING">MISSING</option>
                  <option value="AMBIGUOUS">AMBIGUOUS (Unclear)</option>
                  <option value="CONFLICTING">CONFLICTING</option>
                </select>
                <input
                  value={note}
                  onChange={(e) => setNote(e.target.value)}
                  className="rounded-xl border border-[#DCEAF5] bg-[#F8FBFF] px-3 py-2 text-sm text-[#102449] focus:border-[#06C8D8] focus:outline-none"
                  placeholder="Decision note (optional)"
                />
              </div>
              <div className="flex items-center gap-2">
                <button
                  type="button"
                  disabled={saving}
                  onClick={handleSaveEdit}
                  className="inline-flex items-center gap-1.5 rounded-xl bg-gradient-to-r from-[#06C8D8] to-[#087E98] px-3.5 py-1.5 text-xs font-semibold text-white hover:opacity-95 disabled:opacity-50"
                >
                  <Save className="w-3.5 h-3.5" /> Save Changes
                </button>
                <button
                  type="button"
                  onClick={() => {
                    setEditing(false);
                    setTitle(requirement.title);
                    setDescription(requirement.description);
                    setStatus(requirement.status);
                  }}
                  className="inline-flex items-center gap-1 rounded-xl border border-[#DCEAF5] bg-white px-3 py-1.5 text-xs text-[#60738F] hover:text-[#102449]"
                >
                  Cancel
                </button>
              </div>
            </div>
          )}
        </div>

        <div className="flex sm:flex-col items-end justify-between gap-2 shrink-0">
          <div className="text-right">
            <div className="text-[11px] text-[#60738F]">Confidence</div>
            <div className="text-sm font-bold text-[#102449]">{confidencePct}%</div>
            <div className="mt-1 h-1.5 w-20 rounded-full bg-[#E6F1FA] overflow-hidden">
              <div
                className={`h-full rounded-full ${confidencePct >= 75
                  ? "bg-[#10B981]"
                  : confidencePct >= 50
                    ? "bg-[#F59E0B]"
                    : "bg-red-500"
                  }`}
                style={{ width: `${confidencePct}%` }}
              />
            </div>
          </div>

          <div className="flex items-center gap-1.5">
            <button
              type="button"
              disabled={saving}
              onClick={() => handleDecision("APPROVED")}
              title="Approve finding"
              className="rounded-lg border border-emerald-200 bg-emerald-50 p-1.5 text-emerald-700 hover:bg-emerald-100 transition disabled:opacity-50"
            >
              <Check className="w-3.5 h-3.5" />
            </button>
            <button
              type="button"
              disabled={saving}
              onClick={() => handleDecision("REJECTED")}
              title="Reject finding"
              className="rounded-lg border border-red-200 bg-red-50 p-1.5 text-red-700 hover:bg-red-100 transition disabled:opacity-50"
            >
              <X className="w-3.5 h-3.5" />
            </button>
            <button
              type="button"
              onClick={() => setEditing((v) => !v)}
              title="Edit requirement"
              className="rounded-lg border border-[#DCEAF5] bg-[#F8FBFF] p-1.5 text-[#60738F] hover:text-[#102449] transition"
            >
              <Edit3 className="w-3.5 h-3.5" />
            </button>
            <button
              type="button"
              onClick={() => setExpanded((v) => !v)}
              className="inline-flex items-center gap-1 rounded-lg border border-[#DCEAF5] bg-[#F8FBFF] px-2.5 py-1.5 text-xs font-medium text-[#102449] hover:border-[#06C8D8] transition"
            >
              Evidence
              {expanded ? <ChevronUp className="w-3.5 h-3.5" /> : <ChevronDown className="w-3.5 h-3.5" />}
            </button>
          </div>
        </div>
      </div>

      {requirement.validation_flags.length > 0 && (
        <div className="flex flex-wrap gap-1.5">
          {requirement.validation_flags.map((flag) => (
            <span
              key={flag}
              className="rounded-md bg-amber-50 border border-amber-200 px-2 py-0.5 text-[11px] font-mono text-amber-800"
            >
              {flag}
            </span>
          ))}
        </div>
      )}

      {expanded && (
        <div className="pt-3 border-t border-[#DCEAF5] space-y-3">
          <EvidenceViewer
            sourceEvidence={requirement.source_evidence}
            sourceSpan={requirement.source_span}
            rawRequest={rawRequest}
            isInferred={requirement.is_inferred}
          />
          <div className="grid grid-cols-1 md:grid-cols-2 gap-3 text-xs">
            <div className="rounded-xl bg-[#F8FBFF] p-3 border border-[#DCEAF5]">
              <div className="font-semibold text-[#102449] mb-1">Classification Reason</div>
              <p className="text-[#60738F]">{requirement.classification_reason}</p>
            </div>
            <div className="rounded-xl bg-[#F8FBFF] p-3 border border-[#DCEAF5]">
              <div className="font-semibold text-[#102449] mb-1">Suggested Clarification</div>
              <p className="text-[#60738F]">
                {requirement.suggested_clarification || "None required."}
              </p>
            </div>
          </div>
          {(requirement.depends_on.length > 0 || requirement.conflict_with.length > 0) && (
            <div className="flex flex-wrap gap-4 text-xs text-[#60738F]">
              {requirement.depends_on.length > 0 && (
                <span>
                  Depends on:{" "}
                  <strong className="text-[#102449]">{requirement.depends_on.join(", ")}</strong>
                </span>
              )}
              {requirement.conflict_with.length > 0 && (
                <span>
                  Potential conflict with:{" "}
                  <strong className="text-red-700">{requirement.conflict_with.join(", ")}</strong>
                </span>
              )}
            </div>
          )}

          {/* Inline Reviewer Comments anchored to requirement & source quote */}
          <div className="rounded-xl border border-[#DCEAF5] bg-[#F8FBFF] p-3.5 space-y-2.5">
            <div className="flex items-center gap-1.5 text-xs font-semibold text-[#102449]">
              <MessageSquare className="w-3.5 h-3.5 text-[#087E98]" />
              Reviewer Comments ({comments.length})
            </div>
            {comments.length > 0 && (
              <div className="space-y-2">
                {comments.map((c) => (
                  <div
                    key={c.id}
                    className="rounded-lg border border-[#DCEAF5] bg-white px-3 py-2 text-xs flex items-start justify-between gap-2"
                  >
                    <div className="space-y-0.5">
                      <div className="font-semibold text-[#102449]">
                        {c.author_name || "Reviewer"}{" "}
                        <span className="font-normal text-[#60738F]">
                          · {new Date(c.created_at).toLocaleString()}
                        </span>
                      </div>
                      <p className="text-[#102449]">{c.comment_text}</p>
                      {c.source_quote && (
                        <p className="text-[11px] italic text-[#60738F]">Quote: &ldquo;{c.source_quote}&rdquo;</p>
                      )}
                    </div>
                    {onToggleComment && (
                      <button
                        type="button"
                        onClick={() => onToggleComment(c.id, c.status === "RESOLVED" ? "OPEN" : "RESOLVED")}
                        className={`shrink-0 rounded-md px-2 py-0.5 text-[11px] font-semibold border ${
                          c.status === "RESOLVED"
                            ? "bg-emerald-50 text-emerald-700 border-emerald-200"
                            : "bg-amber-50 text-amber-700 border-amber-200"
                        }`}
                      >
                        {c.status}
                      </button>
                    )}
                  </div>
                ))}
              </div>
            )}
            {onAddComment && (
              <div className="flex gap-2">
                <input
                  value={commentText}
                  onChange={(e) => setCommentText(e.target.value)}
                  placeholder="Add reviewer comment (evidence remains immutable)..."
                  className="flex-1 rounded-lg border border-[#DCEAF5] bg-white px-3 py-1.5 text-xs text-[#102449] focus:border-[#06C8D8] focus:outline-none"
                />
                <button
                  type="button"
                  disabled={addingComment || !commentText.trim()}
                  onClick={handleSubmitComment}
                  className="rounded-lg bg-[#087E98] px-3 py-1.5 text-xs font-semibold text-white hover:opacity-95 disabled:opacity-50"
                >
                  {addingComment ? "Saving..." : "Comment"}
                </button>
              </div>
            )}
          </div>
        </div>
      )}
    </div>
  );
});
