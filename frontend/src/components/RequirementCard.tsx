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
  const evidenceVerified =
    Boolean(requirement.source_span) ||
    (requirement.source_evidence || "").startsWith("Client Clarification:");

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
    <div className="rounded-2xl border border-[#E2DCCB] bg-[#FFFFFF] p-5 shadow-[0_6px_20px_-10px_rgba(49,55,43,0.1)] space-y-3">
      <div className="flex flex-col sm:flex-row sm:items-start justify-between gap-3">
        <div className="space-y-1.5 min-w-0">
          <div className="flex flex-wrap items-center gap-2">
            <span className="font-mono text-xs font-semibold text-[#31372B] bg-[#F4EFE2] border border-[#D6CFBC] px-2 py-0.5 rounded-md">
              {requirement.code}
            </span>
            <RequirementStatusBadge status={requirement.status} />
            <span className="text-[11px] uppercase tracking-wider text-[#5E6556] bg-[#FAF7EE] border border-[#E2DCCB] px-2 py-0.5 rounded-md">
              {requirement.category.replace("_", " ")}
            </span>
            <ReviewStatusBadge status={requirement.human_review_status} />
            <span className="inline-flex items-center gap-1 text-[11px] font-medium text-[#31372B] bg-[#F4EFE2] border border-[#D6CFBC] px-2 py-0.5 rounded-md">
              <Globe className="w-3 h-3" /> {origLang} ({langPct}%)
            </span>
            <span className="text-[11px] font-medium text-[#5E6556] bg-[#FAF7EE] border border-[#E2DCCB] px-2 py-0.5 rounded-md">
              AI: {confidencePct}%
            </span>
            <span
              className={`text-[11px] font-semibold px-2 py-0.5 rounded-md border ${
                evidenceVerified
                  ? "bg-[#EAEBE0] text-[#28301F] border-[#C1C6B0]"
                  : "bg-[#F4EFE0] text-[#5C4E32] border-[#DCD0B2]"
              }`}
            >
              {evidenceVerified ? "Span Verified" : "Unverified Span"}
            </span>
            {requirement.needs_human_review && requirement.human_review_status !== "APPROVED" && (
              <span className="inline-flex items-center gap-1 text-[11px] font-semibold text-[#5C4E32] bg-[#F4EFE0] border border-[#DCD0B2] px-2 py-0.5 rounded-md">
                <Flag className="w-3 h-3" /> Needs Human Review
              </span>
            )}
          </div>

          {!editing ? (
            <>
              <div className="flex flex-wrap items-center justify-between gap-2">
                <h3 className="text-base font-semibold text-[#31372B]">{requirement.title}</h3>
                {hasOriginalTranslation && (
                  <div className="inline-flex rounded-lg border border-[#D6CFBC] bg-[#FAF7EE] p-0.5 text-[11px]">
                    <button
                      type="button"
                      onClick={() => setLangMode("en")}
                      className={`rounded-md px-2 py-0.5 font-medium transition ${
                        langMode === "en" ? "bg-[#31372B] text-[#FAF7EE]" : "text-[#5E6556]"
                      }`}
                    >
                      English
                    </button>
                    <button
                      type="button"
                      onClick={() => setLangMode("orig")}
                      className={`rounded-md px-2 py-0.5 font-medium transition ${
                        langMode === "orig" ? "bg-[#31372B] text-[#FAF7EE]" : "text-[#5E6556]"
                      }`}
                    >
                      Original ({origLang})
                    </button>
                  </div>
                )}
              </div>
              <p className="text-sm text-[#5E6556] leading-relaxed">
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
                className="w-full rounded-xl border border-[#D6CFBC] bg-[#FAF7EE]/60 px-3 py-2 text-sm text-[#31372B] focus:border-[#31372B] focus:bg-[#FFFFFF] focus:outline-none"
                placeholder="Requirement title"
              />
              <textarea
                value={description}
                onChange={(e) => setDescription(e.target.value)}
                rows={3}
                className="w-full rounded-xl border border-[#D6CFBC] bg-[#FAF7EE]/60 px-3 py-2 text-sm text-[#31372B] focus:border-[#31372B] focus:bg-[#FFFFFF] focus:outline-none"
                placeholder="Requirement description"
              />
              <div className="grid grid-cols-1 sm:grid-cols-2 gap-2.5">
                <select
                  value={status}
                  onChange={(e) => setStatus(e.target.value as RequirementStatus)}
                  className="rounded-xl border border-[#D6CFBC] bg-[#FAF7EE]/60 px-3 py-2 text-sm text-[#31372B] focus:border-[#31372B] focus:bg-[#FFFFFF] focus:outline-none"
                >
                  <option value="CONFIRMED">CONFIRMED</option>
                  <option value="MISSING">MISSING</option>
                  <option value="AMBIGUOUS">AMBIGUOUS (Unclear)</option>
                  <option value="CONFLICTING">CONFLICTING</option>
                </select>
                <input
                  value={note}
                  onChange={(e) => setNote(e.target.value)}
                  className="rounded-xl border border-[#D6CFBC] bg-[#FAF7EE]/60 px-3 py-2 text-sm text-[#31372B] focus:border-[#31372B] focus:bg-[#FFFFFF] focus:outline-none"
                  placeholder="Decision note (optional)"
                />
              </div>
              <div className="flex items-center gap-2">
                <button
                  type="button"
                  disabled={saving}
                  onClick={handleSaveEdit}
                  className="inline-flex items-center gap-1.5 rounded-xl bg-[#31372B] hover:bg-[#23281F] px-3.5 py-1.5 text-xs font-semibold text-[#FAF7EE] disabled:opacity-50"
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
                  className="inline-flex items-center gap-1 rounded-xl border border-[#D6CFBC] bg-[#FFFFFF] px-3 py-1.5 text-xs text-[#5E6556] hover:text-[#31372B]"
                >
                  Cancel
                </button>
              </div>
            </div>
          )}
        </div>

        <div className="flex sm:flex-col items-end justify-between gap-2 shrink-0">
          <div className="text-right">
            <div className="text-[11px] text-[#5E6556]">Confidence</div>
            <div className="text-sm font-bold text-[#31372B]">{confidencePct}%</div>
            <div className="mt-1 h-1.5 w-20 rounded-full bg-[#E8E2D2] overflow-hidden">
              <div
                className={`h-full rounded-full ${
                  confidencePct >= 75
                    ? "bg-[#31372B]"
                    : confidencePct >= 50
                      ? "bg-[#5E6556]"
                      : "bg-[#693A32]"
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
              className="rounded-lg border border-[#C1C6B0] bg-[#EAEBE0] p-1.5 text-[#28301F] hover:bg-[#DCE0CE] transition disabled:opacity-50"
            >
              <Check className="w-3.5 h-3.5" />
            </button>
            <button
              type="button"
              disabled={saving}
              onClick={() => handleDecision("REJECTED")}
              title="Reject finding"
              className="rounded-lg border border-[#DEC3BA] bg-[#F3EAE6] p-1.5 text-[#693A32] hover:bg-[#EADAD3] transition disabled:opacity-50"
            >
              <X className="w-3.5 h-3.5" />
            </button>
            <button
              type="button"
              onClick={() => setEditing((v) => !v)}
              title="Edit requirement"
              className="rounded-lg border border-[#D6CFBC] bg-[#FAF7EE] p-1.5 text-[#5E6556] hover:text-[#31372B] transition"
            >
              <Edit3 className="w-3.5 h-3.5" />
            </button>
            <button
              type="button"
              onClick={() => setExpanded((v) => !v)}
              className="inline-flex items-center gap-1 rounded-lg border border-[#D6CFBC] bg-[#FAF7EE] px-2.5 py-1.5 text-xs font-medium text-[#31372B] hover:border-[#31372B] transition"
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
              className="rounded-md bg-[#F4EFE0] border border-[#DCD0B2] px-2 py-0.5 text-[11px] font-mono text-[#5C4E32]"
            >
              {flag}
            </span>
          ))}
        </div>
      )}

      {expanded && (
        <div className="pt-3 border-t border-[#E2DCCB] space-y-3">
          <EvidenceViewer
            sourceEvidence={requirement.source_evidence}
            sourceSpan={requirement.source_span}
            rawRequest={rawRequest}
            isInferred={requirement.is_inferred}
          />
          <div className="grid grid-cols-1 md:grid-cols-2 gap-3 text-xs">
            <div className="rounded-xl bg-[#FAF7EE] p-3 border border-[#E2DCCB]">
              <div className="font-semibold text-[#31372B] mb-1">Classification Reason</div>
              <p className="text-[#5E6556]">{requirement.classification_reason}</p>
            </div>
            <div className="rounded-xl bg-[#FAF7EE] p-3 border border-[#E2DCCB]">
              <div className="font-semibold text-[#31372B] mb-1">Suggested Clarification</div>
              <p className="text-[#5E6556]">
                {requirement.suggested_clarification || "None required."}
              </p>
            </div>
          </div>
          {(requirement.depends_on.length > 0 || requirement.conflict_with.length > 0) && (
            <div className="flex flex-wrap gap-4 text-xs text-[#5E6556]">
              {requirement.depends_on.length > 0 && (
                <span>
                  Depends on:{" "}
                  <strong className="text-[#31372B]">{requirement.depends_on.join(", ")}</strong>
                </span>
              )}
              {requirement.conflict_with.length > 0 && (
                <span>
                  Potential conflict with:{" "}
                  <strong className="text-[#693A32]">{requirement.conflict_with.join(", ")}</strong>
                </span>
              )}
            </div>
          )}

          {/* Inline Reviewer Comments anchored to requirement & source quote */}
          <div className="rounded-xl border border-[#E2DCCB] bg-[#FAF7EE] p-3.5 space-y-2.5">
            <div className="flex items-center gap-1.5 text-xs font-semibold text-[#31372B]">
              <MessageSquare className="w-3.5 h-3.5 text-[#31372B]" />
              Reviewer Comments ({comments.length})
            </div>
            {comments.length > 0 && (
              <div className="space-y-2">
                {comments.map((c) => (
                  <div
                    key={c.id}
                    className="rounded-lg border border-[#E2DCCB] bg-[#FFFFFF] px-3 py-2 text-xs flex items-start justify-between gap-2"
                  >
                    <div className="space-y-0.5">
                      <div className="font-semibold text-[#31372B]">
                        {c.author_name || "Reviewer"}{" "}
                        <span className="font-normal text-[#5E6556]">
                          · {new Date(c.created_at).toLocaleString()}
                        </span>
                      </div>
                      <p className="text-[#31372B]">{c.comment_text}</p>
                      {c.source_quote && (
                        <p className="text-[11px] italic text-[#5E6556]">Quote: &ldquo;{c.source_quote}&rdquo;</p>
                      )}
                    </div>
                    {onToggleComment && (
                      <button
                        type="button"
                        onClick={() => onToggleComment(c.id, c.status === "RESOLVED" ? "OPEN" : "RESOLVED")}
                        className={`shrink-0 rounded-md px-2 py-0.5 text-[11px] font-semibold border ${
                          c.status === "RESOLVED"
                            ? "bg-[#EAEBE0] text-[#28301F] border-[#C1C6B0]"
                            : "bg-[#F4EFE0] text-[#5C4E32] border-[#DCD0B2]"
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
                  className="flex-1 rounded-lg border border-[#D6CFBC] bg-[#FFFFFF] px-3 py-1.5 text-xs text-[#31372B] focus:border-[#31372B] focus:outline-none"
                />
                <button
                  type="button"
                  disabled={addingComment || !commentText.trim()}
                  onClick={handleSubmitComment}
                  className="rounded-lg bg-[#31372B] hover:bg-[#23281F] px-3 py-1.5 text-xs font-semibold text-[#FAF7EE] disabled:opacity-50"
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
