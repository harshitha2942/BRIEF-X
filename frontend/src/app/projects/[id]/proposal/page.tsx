"use client";

import React, { useEffect, useState } from "react";
import Link from "next/link";
import { useParams } from "next/navigation";
import {
  AlertTriangle,
  Briefcase,
  CheckCircle2,
  Download,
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
  ProjectSummary,
  ProposalContent,
  ProposalVersion,
  ScopeVersion,
} from "@/types/briefready";

const LIST_SECTIONS: Array<{
  key: keyof ProposalContent;
  label: string;
  hint: string;
}> = [
    { key: "project_objectives", label: "5. Project Objectives", hint: "Key business goals" },
    { key: "approved_project_scope", label: "6. Approved Project Scope", hint: "Verified scope baseline" },
    { key: "included_features", label: "7. Included Features", hint: "Client-approved features" },
    { key: "excluded_features", label: "8. Excluded Features", hint: "Explicit exclusions & out-of-scope items" },
    {
      key: "optional_features",
      label: "9. Optional Features (Separate Approval Required)",
      hint: "Marked optional; not included in base commitment",
    },
    { key: "deliverables", label: "10. Deliverables", hint: "Tangible deliverables" },
    { key: "client_responsibilities", label: "11. Client Responsibilities", hint: "Client obligations" },
    { key: "developer_responsibilities", label: "12. Developer Responsibilities", hint: "Engineering & delivery obligations" },
    { key: "timeline_and_milestones", label: "13. Timeline & Milestones", hint: "'To be confirmed' unless explicitly supplied" },
    { key: "terms_and_conditions", label: "14. Terms & Conditions", hint: "Scope change and commercial terms" },
  ];

export default function ProjectProposalPage() {
  const params = useParams<{ id: string }>();
  const projectId = params.id;

  const [project, setProject] = useState<ProjectSummary | null>(null);
  const [scope, setScope] = useState<ScopeVersion | null>(null);
  const [proposal, setProposal] = useState<ProposalVersion | null>(null);
  const [content, setContent] = useState<ProposalContent | null>(null);

  const [clientNameInput, setClientNameInput] = useState("");
  const [estimatedCostInput, setEstimatedCostInput] = useState("");
  const [timelineInput, setTimelineInput] = useState("");
  const [decisionNote, setDecisionNote] = useState("");
  const [newItemText, setNewItemText] = useState<Record<string, string>>({});

  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [exporting, setExporting] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [notice, setNotice] = useState<string | null>(null);

  useEffect(() => {
    let active = true;
    (async () => {
      try {
        const proj = await api.getProject(projectId);
        if (active) setProject(proj);

        try {
          const sc = await api.getScope(projectId);
          if (active) setScope(sc);
        } catch (err) {
          if (!(err instanceof ApiError && err.status === 404)) throw err;
        }

        try {
          const prop = await api.getProposal(projectId);
          if (active) {
            setProposal(prop);
            setContent(prop.content);
          }
        } catch (err) {
          if (!(err instanceof ApiError && err.status === 404)) throw err;
        }
      } catch (err) {
        if (active) setError(err instanceof Error ? err.message : "Failed to load proposal.");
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
      const created = await api.saveProposal(projectId, {
        client_name: clientNameInput || undefined,
        estimated_cost: estimatedCostInput || undefined,
        timeline_input: timelineInput || undefined,
        regenerate,
      });
      setProposal(created);
      setContent(created.content);
      setNotice(
        `Generated proposal v${created.version_number}. Unsupplied cost/dates remain "To be confirmed".`
      );
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to generate proposal.");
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
      const created = await api.saveProposal(projectId, {
        content,
        approve,
        decision_note:
          decisionNote.trim() ||
          (approve ? "Proposal approved" : "Saved proposal draft"),
      });
      setProposal(created);
      setContent(created.content);
      setDecisionNote("");
      setNotice(
        approve
          ? `Approved proposal v${created.version_number}!`
          : `Saved proposal draft v${created.version_number}.`
      );
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to save proposal.");
    } finally {
      setSaving(false);
    }
  };

  const handleExportPdf = async () => {
    setExporting(true);
    setError(null);
    try {
      await api.downloadProposalPdf(projectId, proposal?.version_number);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to export proposal PDF.");
    } finally {
      setExporting(false);
    }
  };

  const handleExportDocx = async () => {
    setExporting(true);
    setError(null);
    try {
      await api.downloadProposalDocx(projectId, proposal?.version_number);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to export proposal DOCX.");
    } finally {
      setExporting(false);
    }
  };

  const addListItem = (key: keyof ProposalContent) => {
    if (!content) return;
    const text = (newItemText[key] || "").trim();
    if (!text) return;
    const arr = [...(content[key] as string[]), text];
    setContent({ ...content, [key]: arr });
    setNewItemText({ ...newItemText, [key]: "" });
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
              <h1 className="text-2xl font-bold text-[#31372B]">Proposal Generator</h1>
              {proposal && <BriefApprovalBadge status={proposal.approval_status} />}
              {proposal && (
                <span className="font-mono text-xs font-semibold text-[#31372B] bg-[#F4EFE2] border border-[#D6CFBC] px-2 py-0.5 rounded-md">
                  v{proposal.version_number}
                </span>
              )}
            </div>
            <p className="text-sm text-[#5E6556]">
              Converts approved brief &amp; scope into a complete editable proposal. Never invents client prices or deadlines.
            </p>
          </div>

          <div className="flex flex-wrap items-center gap-2.5">
            {proposal && (
              <>
                <button
                  type="button"
                  disabled={saving}
                  onClick={() => handleGenerate(true)}
                  className="inline-flex items-center gap-1.5 rounded-xl border border-[#D6CFBC] bg-[#FFFFFF] px-3.5 py-2 text-xs sm:text-sm font-semibold text-[#31372B] hover:border-[#31372B] disabled:opacity-50"
                >
                  <RefreshCw className={`w-4 h-4 text-[#31372B] ${saving ? "animate-spin" : ""}`} /> Regenerate
                </button>
                <button
                  type="button"
                  disabled={exporting}
                  onClick={handleExportPdf}
                  className="inline-flex items-center gap-2 rounded-xl bg-[#31372B] hover:bg-[#23281F] px-4 py-2 text-xs sm:text-sm font-semibold text-[#FAF7EE] shadow-sm disabled:opacity-50"
                >
                  {exporting ? (
                    <Loader2 className="w-4 h-4 animate-spin" />
                  ) : (
                    <Download className="w-4 h-4" />
                  )}
                  Export PDF
                </button>
                <button
                  type="button"
                  disabled={exporting}
                  onClick={handleExportDocx}
                  className="inline-flex items-center gap-2 rounded-xl border border-[#D6CFBC] bg-[#FFFFFF] px-4 py-2 text-xs sm:text-sm font-semibold text-[#31372B] hover:border-[#31372B] disabled:opacity-50"
                >
                  <Download className="w-4 h-4 text-[#31372B]" />
                  Export DOCX
                </button>
              </>
            )}
          </div>
        </div>

        <ErrorBanner message={error} onDismiss={() => setError(null)} />
        <SuccessBanner message={notice} onDismiss={() => setNotice(null)} />

        {(!scope || scope.approval_status !== "APPROVED") && (
          <div className="rounded-2xl border border-[#DCD0B2] bg-[#F4EFE0] p-4 flex flex-col sm:flex-row sm:items-center justify-between gap-3 text-xs text-[#31372B]">
            <div className="flex items-start gap-2.5">
              <AlertTriangle className="w-4 h-4 text-[#5C4E32] shrink-0 mt-0.5" />
              <span>
                Scope Status: <strong>{scope ? scope.approval_status : "Not Generated"}</strong>.
                For best accuracy, approve the Project Scope before finalizing your proposal.
              </span>
            </div>
            <Link
              href={`/projects/${projectId}/scope`}
              className="font-semibold text-[#31372B] underline shrink-0"
            >
              Open Scope Generator
            </Link>
          </div>
        )}

        <div className="rounded-2xl border border-[#E2DCCB] bg-[#FFFFFF] p-5 shadow-xs space-y-3">
          <div className="text-xs font-semibold uppercase tracking-wider text-[#31372B]">
            Optional Client &amp; Commercial Inputs (Leave blank for &ldquo;To be confirmed&rdquo;)
          </div>
          <div className="grid grid-cols-1 md:grid-cols-3 gap-3">
            <input
              value={clientNameInput}
              onChange={(e) => setClientNameInput(e.target.value)}
              placeholder="Client / Organization Name (optional)"
              className="rounded-xl border border-[#D6CFBC] bg-[#FAF7EE]/60 px-3.5 py-2 text-xs text-[#31372B] placeholder-[#5E6556]/60 focus:border-[#31372B] focus:bg-[#FFFFFF] focus:outline-none"
            />
            <input
              value={estimatedCostInput}
              onChange={(e) => setEstimatedCostInput(e.target.value)}
              placeholder="Estimated Cost, e.g. $8,500 (optional)"
              className="rounded-xl border border-[#D6CFBC] bg-[#FAF7EE]/60 px-3.5 py-2 text-xs text-[#31372B] placeholder-[#5E6556]/60 focus:border-[#31372B] focus:bg-[#FFFFFF] focus:outline-none"
            />
            <input
              value={timelineInput}
              onChange={(e) => setTimelineInput(e.target.value)}
              placeholder="Milestones, e.g. Week 1 Design; Week 4 Launch"
              className="rounded-xl border border-[#D6CFBC] bg-[#FAF7EE]/60 px-3.5 py-2 text-xs text-[#31372B] placeholder-[#5E6556]/60 focus:border-[#31372B] focus:bg-[#FFFFFF] focus:outline-none"
            />
          </div>
        </div>

        {!content ? (
          <div className="rounded-2xl border border-dashed border-[#D6CFBC] bg-[#FFFFFF] p-10 text-center space-y-4">
            <Briefcase className="w-8 h-8 text-[#31372B] mx-auto" />
            <p className="text-sm text-[#5E6556] max-w-xl mx-auto">
              Generate an editable 15-section client proposal using your project brief and scope.
              Any unspecified cost, client name, or timeline will cleanly display &ldquo;To be confirmed&rdquo;.
            </p>
            <button
              type="button"
              disabled={saving}
              onClick={() => handleGenerate(false)}
              className="inline-flex items-center gap-2 rounded-xl bg-[#31372B] hover:bg-[#23281F] px-5 py-2.5 text-sm font-semibold text-[#FAF7EE] shadow-sm disabled:opacity-50"
            >
              {saving ? <Loader2 className="w-4 h-4 animate-spin" /> : <Sparkles className="w-4 h-4" />}
              Generate Professional Proposal
            </button>
          </div>
        ) : (
          <div className="space-y-6">
            <div className="rounded-2xl border border-[#E2DCCB] bg-[#FFFFFF] p-5 shadow-xs grid grid-cols-1 md:grid-cols-2 gap-4">
              <div className="space-y-1.5">
                <label className="text-xs font-semibold text-[#31372B]">1. Proposal Title</label>
                <input
                  value={content.proposal_title}
                  onChange={(e) => setContent({ ...content, proposal_title: e.target.value })}
                  className="w-full rounded-xl border border-[#D6CFBC] bg-[#FAF7EE]/60 px-3 py-2 text-sm text-[#31372B] focus:border-[#31372B] focus:bg-[#FFFFFF] focus:outline-none"
                />
              </div>
              <div className="space-y-1.5">
                <label className="text-xs font-semibold text-[#31372B]">2. Client Name</label>
                <input
                  value={content.client_name}
                  onChange={(e) => setContent({ ...content, client_name: e.target.value })}
                  className="w-full rounded-xl border border-[#D6CFBC] bg-[#FAF7EE]/60 px-3 py-2 text-sm text-[#31372B] focus:border-[#31372B] focus:bg-[#FFFFFF] focus:outline-none"
                />
              </div>
              <div className="space-y-1.5">
                <label className="text-xs font-semibold text-[#31372B]">3. Project Name</label>
                <input
                  value={content.project_name}
                  onChange={(e) => setContent({ ...content, project_name: e.target.value })}
                  className="w-full rounded-xl border border-[#D6CFBC] bg-[#FAF7EE]/60 px-3 py-2 text-sm text-[#31372B] focus:border-[#31372B] focus:bg-[#FFFFFF] focus:outline-none"
                />
              </div>
              <div className="space-y-1.5">
                <label className="text-xs font-semibold text-[#31372B]">13. Estimated Cost</label>
                <input
                  value={content.estimated_cost}
                  onChange={(e) => setContent({ ...content, estimated_cost: e.target.value })}
                  className="w-full rounded-xl border border-[#D6CFBC] bg-[#FAF7EE]/60 px-3 py-2 text-sm text-[#31372B] focus:border-[#31372B] focus:bg-[#FFFFFF] focus:outline-none"
                />
              </div>
              <div className="md:col-span-2 space-y-1.5">
                <label className="text-xs font-semibold text-[#31372B]">4. Project Overview</label>
                <textarea
                  value={content.project_overview}
                  onChange={(e) => setContent({ ...content, project_overview: e.target.value })}
                  rows={3}
                  className="w-full rounded-xl border border-[#D6CFBC] bg-[#FAF7EE]/60 p-3 text-sm text-[#31372B] focus:border-[#31372B] focus:bg-[#FFFFFF] focus:outline-none"
                />
              </div>
            </div>

            <div className="grid grid-cols-1 lg:grid-cols-2 gap-5">
              {LIST_SECTIONS.map((sec) => {
                const items = (content[sec.key] as string[]) || [];
                return (
                  <div
                    key={sec.key}
                    className="rounded-2xl border border-[#E2DCCB] bg-[#FFFFFF] p-5 shadow-xs space-y-3"
                  >
                    <div>
                      <h3 className="text-sm font-semibold text-[#31372B]">{sec.label}</h3>
                      <p className="text-[11px] text-[#5E6556]">{sec.hint}</p>
                    </div>
                    <div className="space-y-2">
                      {items.length === 0 ? (
                        <p className="text-xs italic text-[#5E6556]/80">No items yet.</p>
                      ) : (
                        items.map((item, idx) => (
                          <div key={`${sec.key}-${idx}`} className="flex items-start gap-2">
                            <input
                              value={item}
                              onChange={(e) => {
                                const next = [...items];
                                next[idx] = e.target.value;
                                setContent({ ...content, [sec.key]: next });
                              }}
                              className="flex-1 rounded-lg border border-[#D6CFBC] bg-[#FAF7EE]/60 px-3 py-1.5 text-xs text-[#31372B] focus:border-[#31372B] focus:bg-[#FFFFFF] focus:outline-none"
                            />
                            <button
                              type="button"
                              onClick={() =>
                                setContent({
                                  ...content,
                                  [sec.key]: items.filter((_, i) => i !== idx),
                                })
                              }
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
                        value={newItemText[sec.key] || ""}
                        onChange={(e) =>
                          setNewItemText({ ...newItemText, [sec.key]: e.target.value })
                        }
                        onKeyDown={(e) => {
                          if (e.key === "Enter") {
                            e.preventDefault();
                            addListItem(sec.key);
                          }
                        }}
                        placeholder="Add item..."
                        className="flex-1 rounded-lg border border-[#D6CFBC] bg-[#FAF7EE]/60 px-3 py-1.5 text-xs text-[#31372B] placeholder-[#5E6556]/60 focus:border-[#31372B] focus:bg-[#FFFFFF] focus:outline-none"
                      />
                      <button
                        type="button"
                        onClick={() => addListItem(sec.key)}
                        className="inline-flex items-center gap-1 rounded-lg border border-[#D6CFBC] bg-[#F4EFE2] px-2.5 py-1.5 text-xs font-semibold text-[#31372B] hover:bg-[#EAE3CE]"
                      >
                        <Plus className="w-3.5 h-3.5" /> Add
                      </button>
                    </div>
                  </div>
                );
              })}
            </div>

            <div className="rounded-2xl border border-[#D6CFBC] bg-[#FFFFFF] p-5 shadow-sm space-y-4">
              <div className="grid grid-cols-1 md:grid-cols-2 gap-3 text-xs">
                <div className="rounded-xl bg-[#FAF7EE] p-3 border border-[#E2DCCB]">
                  <div className="text-[#5E6556]">Proposal Approval Status</div>
                  <div className="font-semibold text-[#31372B] mt-0.5">
                    {proposal?.approval_status || "DRAFT"}
                  </div>
                </div>
                <div className="rounded-xl bg-[#FAF7EE] p-3 border border-[#E2DCCB]">
                  <div className="text-[#5E6556]">Linked Scope Approval Status</div>
                  <div className="font-semibold text-[#31372B] mt-0.5">
                    {content.approval_section?.scope_approval_status || "UNAPPROVED"}
                  </div>
                </div>
              </div>

              <div className="flex flex-col sm:flex-row items-stretch sm:items-center gap-3">
                <input
                  value={decisionNote}
                  onChange={(e) => setDecisionNote(e.target.value)}
                  placeholder="Optional proposal revision or approval note..."
                  className="flex-1 rounded-xl border border-[#D6CFBC] bg-[#FAF7EE]/60 px-3.5 py-2 text-sm text-[#31372B] placeholder-[#5E6556]/60 focus:border-[#31372B] focus:bg-[#FFFFFF] focus:outline-none"
                />
                <button
                  type="button"
                  disabled={saving}
                  onClick={() => handleSave(false)}
                  className="inline-flex items-center justify-center gap-2 rounded-xl border border-[#D6CFBC] bg-[#FFFFFF] px-4 py-2.5 text-sm font-semibold text-[#31372B] hover:bg-[#FAF7EE] disabled:opacity-50"
                >
                  <Save className="w-4 h-4 text-[#31372B]" /> Save Draft Proposal
                </button>
                <button
                  type="button"
                  disabled={saving}
                  onClick={() => handleSave(true)}
                  className="inline-flex items-center justify-center gap-2 rounded-xl bg-[#31372B] hover:bg-[#23281F] px-5 py-2.5 text-sm font-semibold text-[#FAF7EE] disabled:opacity-50"
                >
                  <CheckCircle2 className="w-4 h-4" /> Approve Proposal
                </button>
              </div>
            </div>
          </div>
        )}
      </div>
    </AppShell>
  );
}
