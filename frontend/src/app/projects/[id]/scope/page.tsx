"use client";

import React, { useEffect, useState } from "react";
import Link from "next/link";
import { useParams } from "next/navigation";
import {
  AlertTriangle,
  ArrowRight,
  CheckCircle2,
  Layers,
  Loader2,
  Plus,
  RefreshCw,
  Save,
  Sparkles,
  Trash2,
} from "lucide-react";
import { AppShell } from "@/components/AppShell";
import { ErrorBanner, SuccessBanner } from "@/components/FeedbackBanner";
import { DetailWorkspaceSkeleton } from "@/components/Skeletons";
import { BriefApprovalBadge } from "@/components/StatusBadge";
import { api, ApiError } from "@/lib/api";
import type {
  AdditionalRequirementSuggestion,
  ProjectSummary,
  ScopeContent,
  ScopeVersion,
} from "@/types/briefready";

function StringListEditor({
  title,
  subtitle,
  items,
  accentClass = "text-[#31372B]",
  onChange,
}: {
  title: string;
  subtitle: string;
  items: string[];
  accentClass?: string;
  onChange: (next: string[]) => void;
}) {
  const [draft, setDraft] = useState("");

  const addItem = () => {
    const val = draft.trim();
    if (!val) return;
    onChange([...items, val]);
    setDraft("");
  };

  return (
    <div className="rounded-2xl border border-[#E2DCCB] bg-[#FFFFFF] p-5 shadow-[0_6px_20px_-10px_rgba(49,55,43,0.08)] space-y-3">
      <div>
        <h3 className={`text-sm font-semibold ${accentClass}`}>{title}</h3>
        <p className="text-[11px] text-[#5E6556]">{subtitle}</p>
      </div>
      <div className="space-y-2">
        {items.length === 0 ? (
          <p className="text-xs italic text-[#5E6556]/80">No items in this section yet.</p>
        ) : (
          items.map((item, idx) => (
            <div key={idx} className="flex items-start gap-2">
              <input
                value={item}
                onChange={(e) => {
                  const next = [...items];
                  next[idx] = e.target.value;
                  onChange(next);
                }}
                className="flex-1 rounded-lg border border-[#D6CFBC] bg-[#FAF7EE]/60 px-3 py-1.5 text-xs text-[#31372B] focus:border-[#31372B] focus:bg-[#FFFFFF] focus:outline-none"
              />
              <button
                type="button"
                onClick={() => onChange(items.filter((_, i) => i !== idx))}
                className="rounded-lg p-1.5 text-[#5E6556] hover:bg-[#F3EAE6] hover:text-[#693A32]"
                title="Remove item"
              >
                <Trash2 className="w-3.5 h-3.5" />
              </button>
            </div>
          ))
        )}
      </div>
      <div className="flex items-center gap-2 pt-1">
        <input
          value={draft}
          onChange={(e) => setDraft(e.target.value)}
          onKeyDown={(e) => {
            if (e.key === "Enter") {
              e.preventDefault();
              addItem();
            }
          }}
          placeholder="Add item..."
          className="flex-1 rounded-lg border border-[#D6CFBC] bg-[#FAF7EE]/60 px-3 py-1.5 text-xs text-[#31372B] placeholder-[#5E6556]/60 focus:border-[#31372B] focus:bg-[#FFFFFF] focus:outline-none"
        />
        <button
          type="button"
          onClick={addItem}
          className="inline-flex items-center gap-1 rounded-lg border border-[#D6CFBC] bg-[#F4EFE2] px-2.5 py-1.5 text-xs font-semibold text-[#31372B] hover:bg-[#EAE3CE]"
        >
          <Plus className="w-3.5 h-3.5" /> Add
        </button>
      </div>
    </div>
  );
}

export default function ProjectScopePage() {
  const params = useParams<{ id: string }>();
  const projectId = params.id;

  const [project, setProject] = useState<ProjectSummary | null>(null);
  const [scope, setScope] = useState<ScopeVersion | null>(null);
  const [content, setContent] = useState<ScopeContent | null>(null);
  const [decisionNote, setDecisionNote] = useState("");
  const [newSugTitle, setNewSugTitle] = useState("");
  const [newSugDesc, setNewSugDesc] = useState("");
  const [newSugImpact, setNewSugImpact] = useState("");
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [notice, setNotice] = useState<string | null>(null);

  useEffect(() => {
    let active = true;
    (async () => {
      try {
        const proj = await api.getProject(projectId);
        if (active) setProject(proj);
        try {
          const latest = await api.getScope(projectId);
          if (active) {
            setScope(latest);
            setContent(latest.content);
          }
        } catch (err) {
          if (err instanceof ApiError && err.status === 404) {
            if (active) {
              setScope(null);
              setContent(null);
            }
          } else {
            throw err;
          }
        }
      } catch (err) {
        if (active) setError(err instanceof Error ? err.message : "Failed to load project scope.");
      } finally {
        if (active) setLoading(false);
      }
    })();
    return () => {
      active = false;
    };
  }, [projectId]);

  const handleGenerate = async (regenerate = false) => {
    setSaving(true);
    setError(null);
    setNotice(null);
    try {
      const created = await api.saveScope(projectId, { regenerate });
      setScope(created);
      setContent(created.content);
      setNotice(`Generated project scope v${created.version_number} from approved/confirmed requirements.`);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to generate project scope.");
    } finally {
      setSaving(false);
    }
  };

  const handleSave = async (approve: boolean) => {
    if (!content) return;
    setSaving(true);
    setError(null);
    setNotice(null);
    try {
      const created = await api.saveScope(projectId, {
        content,
        approve,
        decision_note:
          decisionNote.trim() ||
          (approve ? "Scope explicitly approved" : "Saved draft project scope"),
      });
      setScope(created);
      setContent(created.content);
      setDecisionNote("");
      setNotice(
        approve
          ? `Approved project scope v${created.version_number}. Scope approval is recorded independently of proposal approval.`
          : `Saved draft project scope v${created.version_number}.`
      );
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to save project scope.");
    } finally {
      setSaving(false);
    }
  };

  const addSuggestion = () => {
    if (!content || newSugTitle.trim().length < 2 || newSugDesc.trim().length < 3) return;
    const item: AdditionalRequirementSuggestion = {
      title: newSugTitle.trim(),
      description: newSugDesc.trim(),
      impact_note:
        newSugImpact.trim() || "May increase project complexity, cost, or development time.",
      requires_separate_approval: true,
      ai_suggested: false,
    };
    setContent({
      ...content,
      additional_requirements: [...content.additional_requirements, item],
    });
    setNewSugTitle("");
    setNewSugDesc("");
    setNewSugImpact("");
  };

  if (loading) {
    return (
      <AppShell projectId={projectId}>
        <DetailWorkspaceSkeleton />
      </AppShell>
    );
  }

  return (
    <AppShell projectId={projectId} projectTitle={project?.title}>
      <div className="space-y-6">
        <div className="flex flex-col md:flex-row md:items-center justify-between gap-4">
          <div className="space-y-1">
            <div className="flex flex-wrap items-center gap-3">
              <h1 className="text-2xl font-bold text-[#31372B]">Project Scope Generator</h1>
              {scope && <BriefApprovalBadge status={scope.approval_status} />}
              {scope && (
                <span className="font-mono text-xs font-semibold text-[#31372B] bg-[#F4EFE2] border border-[#D6CFBC] px-2 py-0.5 rounded-md">
                  v{scope.version_number}
                </span>
              )}
            </div>
            <p className="text-sm text-[#5E6556]">
              Converts approved &amp; confirmed requirements into Included, Excluded, and AI-suggested Additional Requirements.
            </p>
          </div>

          <div className="flex flex-wrap items-center gap-2.5">
            {scope && (
              <button
                type="button"
                disabled={saving}
                onClick={() => handleGenerate(true)}
                className="inline-flex items-center gap-1.5 rounded-xl border border-[#D6CFBC] bg-[#FFFFFF] px-3.5 py-2 text-xs sm:text-sm font-semibold text-[#31372B] hover:border-[#31372B] disabled:opacity-50"
              >
                <RefreshCw className={`w-4 h-4 text-[#31372B] ${saving ? "animate-spin" : ""}`} /> Regenerate Scope
              </button>
            )}
            <Link
              href={`/projects/${projectId}/proposal`}
              className="inline-flex items-center gap-1.5 rounded-xl border border-[#D6CFBC] bg-[#F4EFE2] px-4 py-2 text-xs sm:text-sm font-semibold text-[#31372B] hover:bg-[#EAE3CE]"
            >
              Proposal Generator <ArrowRight className="w-4 h-4" />
            </Link>
          </div>
        </div>

        <ErrorBanner message={error} onDismiss={() => setError(null)} />
        <SuccessBanner message={notice} onDismiss={() => setNotice(null)} />

        {!content ? (
          <div className="rounded-2xl border border-dashed border-[#D6CFBC] bg-[#FFFFFF] p-10 text-center space-y-4">
            <Layers className="w-8 h-8 text-[#31372B] mx-auto" />
            <p className="text-sm text-[#5E6556] max-w-xl mx-auto">
              Generate a structured project scope from this project&apos;s confirmed &amp; approved requirements.
              AI suggestions are kept strictly separate and never presented as client-approved decisions.
            </p>
            <button
              type="button"
              disabled={saving}
              onClick={() => handleGenerate(false)}
              className="inline-flex items-center gap-2 rounded-xl bg-[#31372B] hover:bg-[#23281F] px-5 py-2.5 text-sm font-semibold text-[#FAF7EE] shadow-sm disabled:opacity-50"
            >
              {saving ? <Loader2 className="w-4 h-4 animate-spin" /> : <Sparkles className="w-4 h-4" />}
              Generate Project Scope
            </button>
          </div>
        ) : (
          <div className="space-y-6">
            {content.unresolved_warnings.length > 0 && (
              <div className="rounded-2xl border border-[#DCD0B2] bg-[#F4EFE0] p-4 space-y-2">
                <div className="flex items-center gap-2 text-sm font-semibold text-[#5C4E32]">
                  <AlertTriangle className="w-4 h-4" />
                  Unresolved Requirements Warning
                </div>
                <ul className="list-disc pl-5 space-y-1 text-xs text-[#31372B]">
                  {content.unresolved_warnings.map((w, i) => (
                    <li key={i}>{w}</li>
                  ))}
                </ul>
              </div>
            )}

            <div className="rounded-2xl border border-[#E2DCCB] bg-[#FFFFFF] p-5 shadow-xs space-y-2">
              <label className="text-sm font-semibold text-[#31372B]">Scope Summary</label>
              <textarea
                value={content.scope_summary}
                onChange={(e) => setContent({ ...content, scope_summary: e.target.value })}
                rows={3}
                className="w-full rounded-xl border border-[#D6CFBC] bg-[#FAF7EE]/60 p-3 text-sm text-[#31372B] focus:border-[#31372B] focus:bg-[#FFFFFF] focus:outline-none"
              />
            </div>

            <div className="space-y-3">
              <h2 className="text-base font-bold text-[#28301F]">
                A. Included Features (Confirmed / Approved)
              </h2>
              <div className="grid grid-cols-1 lg:grid-cols-3 gap-4">
                <StringListEditor
                  title="Included Features"
                  subtitle="Features explicitly confirmed or approved by the client"
                  items={content.included_features}
                  accentClass="text-[#28301F]"
                  onChange={(next) => setContent({ ...content, included_features: next })}
                />
                <StringListEditor
                  title="Included Functionalities"
                  subtitle="Core functional & non-functional capabilities in scope"
                  items={content.included_functionalities}
                  accentClass="text-[#28301F]"
                  onChange={(next) => setContent({ ...content, included_functionalities: next })}
                />
                <StringListEditor
                  title="Agreed Deliverables"
                  subtitle="Tangible outputs included in this scope"
                  items={content.agreed_deliverables}
                  accentClass="text-[#28301F]"
                  onChange={(next) => setContent({ ...content, agreed_deliverables: next })}
                />
              </div>
            </div>

            <div className="space-y-3">
              <h2 className="text-base font-bold text-[#5C4E32]">
                B. Excluded Features (Explicit vs Not in Approved Scope)
              </h2>
              <div className="grid grid-cols-1 lg:grid-cols-2 gap-4">
                <StringListEditor
                  title="Explicitly Excluded by Client"
                  subtitle="Features explicitly rejected or excluded during review"
                  items={content.explicitly_excluded}
                  accentClass="text-[#693A32]"
                  onChange={(next) => setContent({ ...content, explicitly_excluded: next })}
                />
                <StringListEditor
                  title="Not Included / Not Mentioned in Approved Scope"
                  subtitle="Unconfirmed, missing, or unmentioned items — NOT claimed as explicitly rejected"
                  items={content.not_in_approved_scope}
                  accentClass="text-[#5C4E32]"
                  onChange={(next) => setContent({ ...content, not_in_approved_scope: next })}
                />
              </div>
            </div>

            <div className="rounded-2xl border border-[#D6CFBC] bg-[#FFFFFF] p-5 shadow-xs space-y-4">
              <div>
                <h2 className="text-base font-bold text-[#31372B]">
                  C. Additional Requirements (AI-Suggested • Separate Approval Required)
                </h2>
                <p className="text-xs text-[#5E6556]">
                  Optional enhancements that may increase complexity, cost, or development time. Never treated as client-approved scope.
                </p>
              </div>

              <div className="space-y-3">
                {content.additional_requirements.length === 0 ? (
                  <p className="text-xs italic text-[#5E6556]/80">
                    No additional AI suggestions recorded.
                  </p>
                ) : (
                  content.additional_requirements.map((sug, idx) => (
                    <div
                      key={idx}
                      className="rounded-xl border border-[#E2DCCB] bg-[#FAF7EE] p-4 space-y-2"
                    >
                      <div className="flex items-center justify-between gap-2">
                        <span className="inline-flex items-center gap-1 rounded-md bg-[#31372B] px-2 py-0.5 text-[11px] font-semibold text-[#FAF7EE]">
                          {sug.ai_suggested ? "AI Suggestion" : "Optional Addition"} • Requires Separate Approval
                        </span>
                        <button
                          type="button"
                          onClick={() =>
                            setContent({
                              ...content,
                              additional_requirements: content.additional_requirements.filter(
                                (_, i) => i !== idx
                              ),
                            })
                          }
                          className="rounded-lg p-1 text-[#5E6556] hover:bg-[#F3EAE6] hover:text-[#693A32]"
                          title="Remove suggestion"
                        >
                          <Trash2 className="w-3.5 h-3.5" />
                        </button>
                      </div>
                      <input
                        value={sug.title}
                        onChange={(e) => {
                          const next = [...content.additional_requirements];
                          next[idx] = { ...sug, title: e.target.value };
                          setContent({ ...content, additional_requirements: next });
                        }}
                        className="w-full rounded-lg border border-[#D6CFBC] bg-[#FFFFFF] px-3 py-1.5 text-xs font-semibold text-[#31372B] focus:border-[#31372B] focus:outline-none"
                      />
                      <textarea
                        value={sug.description}
                        onChange={(e) => {
                          const next = [...content.additional_requirements];
                          next[idx] = { ...sug, description: e.target.value };
                          setContent({ ...content, additional_requirements: next });
                        }}
                        rows={2}
                        className="w-full rounded-lg border border-[#D6CFBC] bg-[#FFFFFF] px-3 py-1.5 text-xs text-[#5E6556] focus:border-[#31372B] focus:outline-none"
                      />
                      <input
                        value={sug.impact_note}
                        onChange={(e) => {
                          const next = [...content.additional_requirements];
                          next[idx] = { ...sug, impact_note: e.target.value };
                          setContent({ ...content, additional_requirements: next });
                        }}
                        className="w-full rounded-lg border border-[#D6CFBC] bg-[#FFFFFF] px-3 py-1.5 text-[11px] text-[#5C4E32] focus:border-[#31372B] focus:outline-none"
                      />
                    </div>
                  ))
                )}
              </div>

              <div className="grid grid-cols-1 md:grid-cols-3 gap-2 pt-2 border-t border-[#E2DCCB]">
                <input
                  value={newSugTitle}
                  onChange={(e) => setNewSugTitle(e.target.value)}
                  placeholder="Optional feature title..."
                  className="rounded-lg border border-[#D6CFBC] bg-[#FAF7EE]/60 px-3 py-1.5 text-xs text-[#31372B] focus:border-[#31372B] focus:bg-[#FFFFFF] focus:outline-none"
                />
                <input
                  value={newSugDesc}
                  onChange={(e) => setNewSugDesc(e.target.value)}
                  placeholder="Description..."
                  className="rounded-lg border border-[#D6CFBC] bg-[#FAF7EE]/60 px-3 py-1.5 text-xs text-[#31372B] focus:border-[#31372B] focus:bg-[#FFFFFF] focus:outline-none"
                />
                <div className="flex gap-2">
                  <input
                    value={newSugImpact}
                    onChange={(e) => setNewSugImpact(e.target.value)}
                    placeholder="Cost/time impact note..."
                    className="flex-1 rounded-lg border border-[#D6CFBC] bg-[#FAF7EE]/60 px-3 py-1.5 text-xs text-[#31372B] focus:border-[#31372B] focus:bg-[#FFFFFF] focus:outline-none"
                  />
                  <button
                    type="button"
                    onClick={addSuggestion}
                    className="inline-flex items-center gap-1 rounded-lg border border-[#D6CFBC] bg-[#F4EFE2] px-3 py-1.5 text-xs font-semibold text-[#31372B] hover:bg-[#EAE3CE]"
                  >
                    <Plus className="w-3.5 h-3.5" /> Add
                  </button>
                </div>
              </div>
            </div>

            <div className="rounded-2xl border border-[#D6CFBC] bg-[#FFFFFF] p-5 shadow-sm space-y-3">
              <div className="text-sm font-semibold text-[#31372B]">
                Scope Approval Status:{" "}
                <span className="underline decoration-[#D6CFBC] underline-offset-4">{scope?.approval_status || "DRAFT"}</span>
              </div>
              <div className="flex flex-col sm:flex-row items-stretch sm:items-center gap-3">
                <input
                  value={decisionNote}
                  onChange={(e) => setDecisionNote(e.target.value)}
                  placeholder="Optional scope revision or approval note..."
                  className="flex-1 rounded-xl border border-[#D6CFBC] bg-[#FAF7EE]/60 px-3.5 py-2 text-sm text-[#31372B] placeholder-[#5E6556]/60 focus:border-[#31372B] focus:bg-[#FFFFFF] focus:outline-none"
                />
                <button
                  type="button"
                  disabled={saving}
                  onClick={() => handleSave(false)}
                  className="inline-flex items-center justify-center gap-2 rounded-xl border border-[#D6CFBC] bg-[#FFFFFF] px-4 py-2.5 text-sm font-semibold text-[#31372B] hover:bg-[#FAF7EE] disabled:opacity-50"
                >
                  <Save className="w-4 h-4 text-[#31372B]" /> Save Draft Scope
                </button>
                <button
                  type="button"
                  disabled={saving}
                  onClick={() => handleSave(true)}
                  className="inline-flex items-center justify-center gap-2 rounded-xl bg-[#31372B] hover:bg-[#23281F] px-5 py-2.5 text-sm font-semibold text-[#FAF7EE] disabled:opacity-50"
                >
                  <CheckCircle2 className="w-4 h-4" /> Approve &amp; Save Scope
                </button>
              </div>
            </div>
          </div>
        )}
      </div>
    </AppShell>
  );
}
