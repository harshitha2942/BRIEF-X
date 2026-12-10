"use client";

import React, { useEffect, useState } from "react";
import { useParams } from "next/navigation";
import {
  AlertTriangle,
  CheckCircle2,
  Clock,
  FileText,
  Globe,
  Layers,
  Loader2,
  MessageSquareMore,
  Send,
  ShieldAlert,
  ShieldCheck,
  ThumbsDown,
  ThumbsUp,
} from "lucide-react";
import { BriefReadyLogo } from "@/components/BriefReadyLogo";
import { CompletenessIndicator } from "@/components/CompletenessIndicator";
import { ErrorBanner, SuccessBanner } from "@/components/FeedbackBanner";
import { DetailWorkspaceSkeleton } from "@/components/Skeletons";
import { PriorityBadge, RequirementStatusBadge } from "@/components/StatusBadge";
import { api } from "@/lib/api";
import type { PortalSubmitResult, PublicPortalView } from "@/types/briefready";

export default function PublicClientPortalPage() {
  const params = useParams<{ token: string }>();
  const token = params.token;

  const [portal, setPortal] = useState<PublicPortalView | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [notice, setNotice] = useState<string | null>(null);
  const [lastResult, setLastResult] = useState<PortalSubmitResult | null>(null);

  const [langMode, setLangMode] = useState<"client" | "en">("client");
  const [clientName, setClientName] = useState("");
  const [answers, setAnswers] = useState<Record<string, string>>({});
  const [additionalInfo, setAdditionalInfo] = useState("");
  const [submittingClarifications, setSubmittingClarifications] = useState(false);

  const [scopeComment, setScopeComment] = useState("");
  const [proposalComment, setProposalComment] = useState("");
  const [submittingApproval, setSubmittingApproval] = useState(false);

  useEffect(() => {
    let active = true;
    api
      .getPublicPortal(token)
      .then((view) => {
        if (!active) return;
        setPortal(view);
        setClientName(view.client_name || "");
        const initialAns: Record<string, string> = {};
        view.questions.forEach((q) => {
          if (q.user_answer) initialAns[q.id] = q.user_answer;
        });
        setAnswers(initialAns);
      })
      .catch((err) => {
        if (active) setError(err instanceof Error ? err.message : "Failed to open client portal.");
      })
      .finally(() => {
        if (active) setLoading(false);
      });
    return () => {
      active = false;
    };
  }, [token]);

  const handleSubmitClarifications = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!portal) return;
    setSubmittingClarifications(true);
    setError(null);
    setNotice(null);
    try {
      const answerPayload = Object.entries(answers)
        .filter(([, val]) => val.trim().length > 0)
        .map(([question_id, answer]) => ({ question_id, answer: answer.trim() }));
      const res = await api.submitPortalClarifications(token, {
        client_name: clientName.trim() || "Client",
        answers: answerPayload,
        additional_information: additionalInfo.trim() || undefined,
        response_language: portal.preferred_client_language || "en",
      });
      setLastResult(res);
      setPortal(res.portal);
      setAdditionalInfo("");
      setNotice(res.message);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Unable to submit clarification answers.");
    } finally {
      setSubmittingClarifications(false);
    }
  };

  const handleApproval = async (artifactType: "SCOPE" | "PROPOSAL", decision: "APPROVED" | "REJECTED") => {
    setSubmittingApproval(true);
    setError(null);
    setNotice(null);
    try {
      const updated = await api.submitPortalApproval(token, {
        artifact_type: artifactType,
        decision,
        client_name: clientName.trim() || "Client",
        comment: (artifactType === "SCOPE" ? scopeComment : proposalComment).trim() || undefined,
      });
      setPortal(updated);
      setNotice(`Recorded your ${decision} decision for ${artifactType}.`);
      if (artifactType === "SCOPE") setScopeComment("");
      else setProposalComment("");
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to record decision.");
    } finally {
      setSubmittingApproval(false);
    }
  };

  if (loading) {
    return (
      <div className="min-h-screen bg-[#FAF7EE] p-6">
        <div className="max-w-5xl mx-auto">
          <DetailWorkspaceSkeleton />
        </div>
      </div>
    );
  }

  if (!portal) {
    return (
      <div className="min-h-screen bg-[#FAF7EE] flex items-center justify-center p-6">
        <div className="max-w-md w-full rounded-3xl border border-[#E2DCCB] bg-[#FFFFFF] p-8 shadow-sm text-center space-y-4">
          <div className="mx-auto flex h-12 w-12 items-center justify-center rounded-2xl bg-[#F3EAE6] text-[#693A32]">
            <ShieldAlert className="w-6 h-6" />
          </div>
          <h1 className="text-xl font-bold text-[#31372B]">Client Portal Link Unavailable</h1>
          <p className="text-sm text-[#5E6556]">{error || "This link may be invalid, expired, or revoked."}</p>
        </div>
      </div>
    );
  }

  return (
    <div className="min-h-screen bg-[#FAF7EE] text-[#31372B]">
      <header className="bg-[#31372B] text-[#FAF7EE] border-b border-[#252A20]">
        <div className="max-w-5xl mx-auto px-6 py-4 flex flex-col sm:flex-row sm:items-center justify-between gap-4">
          <BriefReadyLogo variant="dark-bg" />
          <div className="flex flex-wrap items-center gap-3 text-xs">
            <span className="inline-flex items-center gap-1.5 rounded-full bg-[#FAF7EE]/10 px-3 py-1 border border-[#FAF7EE]/15">
              <Globe className="w-3.5 h-3.5 text-[#D5D0BE]" />
              Detected: {portal.detected_language.toUpperCase()} ({Math.round(portal.language_confidence * 100)}%)
            </span>
            <span className="inline-flex items-center gap-1.5 rounded-full bg-[#FAF7EE]/10 px-3 py-1 border border-[#FAF7EE]/15">
              <Clock className="w-3.5 h-3.5 text-[#D5D0BE]" />
              Expires {new Date(portal.expires_at).toLocaleDateString()}
            </span>
            <div className="inline-flex rounded-lg bg-[#FAF7EE]/10 p-0.5">
              <button
                type="button"
                onClick={() => setLangMode("client")}
                className={`rounded-md px-2.5 py-1 font-medium transition ${
                  langMode === "client" ? "bg-[#FAF7EE] text-[#31372B]" : "text-[#FAF7EE]/80"
                }`}
              >
                Original ({portal.preferred_client_language.toUpperCase()})
              </button>
              <button
                type="button"
                onClick={() => setLangMode("en")}
                className={`rounded-md px-2.5 py-1 font-medium transition ${
                  langMode === "en" ? "bg-[#FAF7EE] text-[#31372B]" : "text-[#FAF7EE]/80"
                }`}
              >
                English
              </button>
            </div>
          </div>
        </div>
      </header>

      <main className="max-w-5xl mx-auto px-6 py-8 space-y-6">
        <ErrorBanner message={error} onDismiss={() => setError(null)} />
        <SuccessBanner message={notice} onDismiss={() => setNotice(null)} />

        {lastResult && (
          <div className="rounded-2xl border border-[#D6CFBC] bg-[#F4EFE2] p-5 space-y-2 text-xs text-[#31372B]">
            <div className="font-semibold text-sm text-[#31372B] flex items-center gap-2">
              <ShieldCheck className="w-4 h-4" />
              Automatic Revalidation Summary ({lastResult.reanalysed_requirements_count} requirement(s) updated)
            </div>
            <p>
              Updated Completeness Score: <strong>{lastResult.completeness.score}%</strong>. Project owner review remains mandatory before final publication.
            </p>
            {lastResult.scope_impact_notes.map((n, i) => (
              <p key={`s-${i}`} className="text-[#5E6556]">• Scope Note: {n}</p>
            ))}
            {lastResult.proposal_impact_notes.map((n, i) => (
              <p key={`p-${i}`} className="text-[#5E6556]">• Proposal Note: {n}</p>
            ))}
          </div>
        )}

        {/* Project Summary & Completeness */}
        <section className="rounded-3xl border border-[#E2DCCB] bg-[#FFFFFF] p-6 shadow-xs space-y-4">
          <div className="flex flex-col md:flex-row md:items-center justify-between gap-4">
            <div className="space-y-1">
              <span className="text-xs font-semibold uppercase tracking-wider text-[#5E6556]">
                Shared Client Collaboration Workspace
              </span>
              <h1 className="text-2xl font-bold text-[#31372B]">{portal.title}</h1>
            </div>
            <div className="min-w-[220px]">
              <CompletenessIndicator breakdown={portal.completeness} compact />
            </div>
          </div>
          <p className="text-sm text-[#5E6556] leading-relaxed bg-[#FAF7EE] rounded-2xl p-4 border border-[#E2DCCB]">
            {portal.project_summary}
          </p>
          <div className="max-w-xs">
            <label className="block text-xs font-semibold text-[#31372B] mb-1">Your Name (recorded on submissions)</label>
            <input
              value={clientName}
              onChange={(e) => setClientName(e.target.value)}
              placeholder="Client full name"
              className="w-full rounded-xl border border-[#D6CFBC] bg-[#FAF7EE]/60 px-3 py-2 text-sm text-[#31372B] focus:border-[#31372B] focus:bg-[#FFFFFF] focus:outline-none"
            />
          </div>
        </section>

        {/* Requirements Overview */}
        <section className="grid grid-cols-1 md:grid-cols-2 gap-5">
          <div className="rounded-2xl border border-[#E2DCCB] bg-[#FFFFFF] p-5 space-y-3">
            <h2 className="text-base font-bold text-[#31372B] flex items-center gap-2">
              <CheckCircle2 className="w-4 h-4 text-[#28301F]" />
              Confirmed Requirements ({portal.confirmed_requirements.length})
            </h2>
            {portal.confirmed_requirements.length === 0 ? (
              <p className="text-xs text-[#5E6556]">No confirmed requirements yet.</p>
            ) : (
              <div className="space-y-2.5 max-h-96 overflow-y-auto pr-1">
                {portal.confirmed_requirements.map((r) => (
                  <div key={r.id} className="rounded-xl border border-[#E2DCCB] bg-[#FAF7EE] p-3 space-y-1">
                    <div className="flex items-center justify-between gap-2">
                      <span className="font-mono text-xs font-semibold text-[#31372B]">{r.code}</span>
                      <RequirementStatusBadge status={r.status} />
                    </div>
                    <div className="text-sm font-semibold text-[#31372B]">{r.title}</div>
                    <p className="text-xs text-[#5E6556]">
                      {langMode === "client" && r.original_text ? r.original_text : r.english_interpretation || r.description}
                    </p>
                    {r.source_evidence && (
                      <p className="text-[11px] italic text-[#5E6556]">Evidence: &ldquo;{r.source_evidence}&rdquo;</p>
                    )}
                  </div>
                ))}
              </div>
            )}
          </div>

          <div className="rounded-2xl border border-[#E2DCCB] bg-[#FFFFFF] p-5 space-y-3">
            <h2 className="text-base font-bold text-[#31372B] flex items-center gap-2">
              <AlertTriangle className="w-4 h-4 text-[#5C4E32]" />
              Missing, Unclear &amp; Conflicting ({portal.attention_requirements.length})
            </h2>
            {portal.attention_requirements.length === 0 ? (
              <p className="text-xs text-[#5E6556]">All requirements are currently confirmed.</p>
            ) : (
              <div className="space-y-2.5 max-h-96 overflow-y-auto pr-1">
                {portal.attention_requirements.map((r) => (
                  <div key={r.id} className="rounded-xl border border-[#DCD0B2] bg-[#F4EFE0]/70 p-3 space-y-1">
                    <div className="flex items-center justify-between gap-2">
                      <span className="font-mono text-xs font-semibold text-[#31372B]">{r.code}</span>
                      <RequirementStatusBadge status={r.status} />
                    </div>
                    <div className="text-sm font-semibold text-[#31372B]">{r.title}</div>
                    <p className="text-xs text-[#5E6556]">
                      {langMode === "client" && r.original_text ? r.original_text : r.english_interpretation || r.description}
                    </p>
                    {r.suggested_clarification && (
                      <p className="text-[11px] text-[#5C4E32] font-medium">Needed: {r.suggested_clarification}</p>
                    )}
                  </div>
                ))}
              </div>
            )}
          </div>
        </section>

        {/* Clarification Questions Submission */}
        <form onSubmit={handleSubmitClarifications} className="rounded-3xl border border-[#E2DCCB] bg-[#FFFFFF] p-6 space-y-4">
          <div className="flex items-center justify-between gap-2">
            <h2 className="text-lg font-bold text-[#31372B] flex items-center gap-2">
              <MessageSquareMore className="w-5 h-5 text-[#31372B]" />
              Clarification Questions ({portal.questions.length})
            </h2>
          </div>

          {portal.questions.map((q) => (
            <div key={q.id} className="rounded-2xl border border-[#E2DCCB] bg-[#FAF7EE] p-4 space-y-2.5">
              <div className="flex flex-wrap items-center gap-2">
                <PriorityBadge priority={q.priority} />
                {q.related_requirement_code && (
                  <span className="font-mono text-xs font-semibold text-[#31372B]">{q.related_requirement_code}</span>
                )}
                <span className="text-xs text-[#5E6556]">Status: {q.status}</span>
              </div>
              <div className="text-sm font-semibold text-[#31372B]">
                {langMode === "en" && q.question_text_en ? q.question_text_en : q.question_text}
              </div>
              <p className="text-xs text-[#5E6556]">{q.explanation}</p>
              {q.suggested_options.length > 0 && (
                <div className="flex flex-wrap gap-1.5">
                  {q.suggested_options.map((opt) => (
                    <button
                      key={opt}
                      type="button"
                      onClick={() => setAnswers((prev) => ({ ...prev, [q.id]: opt }))}
                      className="rounded-lg border border-[#D6CFBC] bg-[#FFFFFF] px-2.5 py-1 text-xs text-[#31372B] hover:border-[#31372B]"
                    >
                      {opt}
                    </button>
                  ))}
                </div>
              )}
              <textarea
                rows={2}
                value={answers[q.id] || ""}
                onChange={(e) => setAnswers((prev) => ({ ...prev, [q.id]: e.target.value }))}
                placeholder="Type your response..."
                className="w-full rounded-xl border border-[#D6CFBC] bg-[#FFFFFF] px-3 py-2 text-sm text-[#31372B] focus:border-[#31372B] focus:outline-none"
              />
            </div>
          ))}

          <div>
            <label className="block text-xs font-semibold text-[#31372B] mb-1">
              Additional Project Details / New Requests (Optional)
            </label>
            <textarea
              rows={3}
              value={additionalInfo}
              onChange={(e) => setAdditionalInfo(e.target.value)}
              placeholder="Share any additional requirements, deadlines, or constraints..."
              className="w-full rounded-xl border border-[#D6CFBC] bg-[#FAF7EE]/60 px-3 py-2 text-sm text-[#31372B] focus:border-[#31372B] focus:bg-[#FFFFFF] focus:outline-none"
            />
          </div>

          <button
            type="submit"
            disabled={submittingClarifications}
            className="inline-flex items-center gap-2 rounded-xl bg-[#31372B] hover:bg-[#23281F] px-5 py-2.5 text-sm font-semibold text-[#FAF7EE] shadow-sm disabled:opacity-50"
          >
            {submittingClarifications ? <Loader2 className="w-4 h-4 animate-spin" /> : <Send className="w-4 h-4" />}
            Submit Responses &amp; Revalidate
          </button>
        </form>

        {/* Scope & Proposal Review / Approval */}
        <section className="grid grid-cols-1 lg:grid-cols-2 gap-6">
          <div className="rounded-3xl border border-[#E2DCCB] bg-[#FFFFFF] p-6 space-y-4">
            <h2 className="text-lg font-bold text-[#31372B] flex items-center gap-2">
              <Layers className="w-5 h-5 text-[#31372B]" />
              Project Scope Review
            </h2>
            {!portal.latest_scope ? (
              <p className="text-xs text-[#5E6556]">Project scope has not been shared yet.</p>
            ) : (
              <>
                <p className="text-xs text-[#5E6556]">{portal.latest_scope.content.scope_summary}</p>
                <div className="text-xs space-y-2">
                  <div>
                    <strong className="text-[#31372B]">Included Features:</strong>
                    <ul className="list-disc pl-4 text-[#5E6556]">
                      {portal.latest_scope.content.included_features.map((f, i) => <li key={i}>{f}</li>)}
                    </ul>
                  </div>
                  <div>
                    <strong className="text-[#31372B]">Excluded Features:</strong>
                    <ul className="list-disc pl-4 text-[#5E6556]">
                      {portal.latest_scope.content.explicitly_excluded.map((f, i) => <li key={i}>{f}</li>)}
                    </ul>
                  </div>
                </div>
                <textarea
                  rows={2}
                  value={scopeComment}
                  onChange={(e) => setScopeComment(e.target.value)}
                  placeholder="Optional approval or rejection feedback..."
                  className="w-full rounded-xl border border-[#D6CFBC] bg-[#FAF7EE]/60 px-3 py-2 text-xs text-[#31372B]"
                />
                <div className="flex gap-2">
                  <button
                    type="button"
                    disabled={submittingApproval}
                    onClick={() => handleApproval("SCOPE", "APPROVED")}
                    className="inline-flex items-center gap-1.5 rounded-xl bg-[#31372B] hover:bg-[#23281F] px-4 py-2 text-xs font-semibold text-[#FAF7EE] disabled:opacity-50"
                  >
                    <ThumbsUp className="w-3.5 h-3.5" /> Approve Scope
                  </button>
                  <button
                    type="button"
                    disabled={submittingApproval}
                    onClick={() => handleApproval("SCOPE", "REJECTED")}
                    className="inline-flex items-center gap-1.5 rounded-xl border border-[#DEC3BA] bg-[#F3EAE6] px-4 py-2 text-xs font-semibold text-[#693A32] hover:bg-[#EADAD3] disabled:opacity-50"
                  >
                    <ThumbsDown className="w-3.5 h-3.5" /> Request Changes
                  </button>
                </div>
              </>
            )}
          </div>

          <div className="rounded-3xl border border-[#E2DCCB] bg-[#FFFFFF] p-6 space-y-4">
            <h2 className="text-lg font-bold text-[#31372B] flex items-center gap-2">
              <FileText className="w-5 h-5 text-[#31372B]" />
              Project Proposal Review
            </h2>
            {!portal.latest_proposal ? (
              <p className="text-xs text-[#5E6556]">Project proposal has not been generated yet.</p>
            ) : (
              <>
                <div className="text-sm font-semibold text-[#31372B]">{portal.latest_proposal.content.proposal_title}</div>
                <p className="text-xs text-[#5E6556]">{portal.latest_proposal.content.project_overview}</p>
                <div className="grid grid-cols-2 gap-2 text-xs bg-[#FAF7EE] p-3 rounded-xl border border-[#E2DCCB]">
                  <div>
                    <span className="text-[#5E6556]">Estimated Cost:</span>{" "}
                    <strong className="text-[#31372B]">{portal.latest_proposal.content.estimated_cost}</strong>
                  </div>
                  <div>
                    <span className="text-[#5E6556]">Version:</span>{" "}
                    <strong className="text-[#31372B]">v{portal.latest_proposal.version_number}</strong>
                  </div>
                </div>
                <textarea
                  rows={2}
                  value={proposalComment}
                  onChange={(e) => setProposalComment(e.target.value)}
                  placeholder="Optional proposal review comments..."
                  className="w-full rounded-xl border border-[#D6CFBC] bg-[#FAF7EE]/60 px-3 py-2 text-xs text-[#31372B]"
                />
                <div className="flex gap-2">
                  <button
                    type="button"
                    disabled={submittingApproval}
                    onClick={() => handleApproval("PROPOSAL", "APPROVED")}
                    className="inline-flex items-center gap-1.5 rounded-xl bg-[#31372B] hover:bg-[#23281F] px-4 py-2 text-xs font-semibold text-[#FAF7EE] disabled:opacity-50"
                  >
                    <ThumbsUp className="w-3.5 h-3.5" /> Approve Proposal
                  </button>
                  <button
                    type="button"
                    disabled={submittingApproval}
                    onClick={() => handleApproval("PROPOSAL", "REJECTED")}
                    className="inline-flex items-center gap-1.5 rounded-xl border border-[#DEC3BA] bg-[#F3EAE6] px-4 py-2 text-xs font-semibold text-[#693A32] hover:bg-[#EADAD3] disabled:opacity-50"
                  >
                    <ThumbsDown className="w-3.5 h-3.5" /> Reject Proposal
                  </button>
                </div>
              </>
            )}
          </div>
        </section>
      </main>
    </div>
  );
}
