"use client";

import React, { useEffect, useState } from "react";
import { useParams } from "next/navigation";
import { AlertTriangle, GitCompare, Loader2, ShieldAlert, Sparkles } from "lucide-react";
import { AppShell } from "@/components/AppShell";
import { ErrorBanner, SuccessBanner } from "@/components/FeedbackBanner";
import { DetailWorkspaceSkeleton } from "@/components/Skeletons";
import { api } from "@/lib/api";
import type { ChangeImpactRecord, ProjectSummary, SectionDiffItem, VersionCompareData } from "@/types/briefready";

function SectionDiffList({ title, sections }: { title: string; sections: SectionDiffItem[] }) {
  return (
    <div className="rounded-3xl border border-[#DCEAF5] bg-white p-5 space-y-3">
      <h3 className="text-base font-bold text-[#102449]">{title}</h3>
      {sections.length === 0 ? (
        <p className="text-xs text-[#60738F]">No saved versions to compare yet.</p>
      ) : (
        <div className="space-y-2.5">
          {sections.map((sec) => (
            <div key={sec.section} className="rounded-2xl border border-[#DCEAF5] bg-[#F8FBFF] p-3.5 text-xs space-y-2">
              <div className="flex items-center justify-between gap-2">
                <span className="font-semibold text-[#102449]">{sec.section}</span>
                <span
                  className={`rounded-full px-2 py-0.5 font-semibold border ${
                    sec.change_type === "ADDED"
                      ? "bg-emerald-50 text-emerald-700 border-emerald-200"
                      : sec.change_type === "REMOVED"
                        ? "bg-red-50 text-red-700 border-red-200"
                        : sec.change_type === "MODIFIED"
                          ? "bg-amber-50 text-amber-700 border-amber-200"
                          : "bg-slate-100 text-[#60738F] border-slate-200"
                  }`}
                >
                  {sec.change_type}
                </span>
              </div>
              {(sec.added_items.length > 0 || sec.removed_items.length > 0) && (
                <div className="grid grid-cols-1 md:grid-cols-2 gap-2">
                  <div className="rounded-xl bg-white p-2.5 border border-[#DCEAF5]">
                    <div className="font-semibold text-red-700 mb-1">Removed / Previous</div>
                    {sec.removed_items.length === 0 ? (
                      <span className="text-[#60738F]">None</span>
                    ) : (
                      sec.removed_items.map((x, i) => <div key={i} className="text-red-700">- {x}</div>)
                    )}
                  </div>
                  <div className="rounded-xl bg-white p-2.5 border border-[#DCEAF5]">
                    <div className="font-semibold text-emerald-700 mb-1">Added / Current</div>
                    {sec.added_items.length === 0 ? (
                      <span className="text-[#60738F]">None</span>
                    ) : (
                      sec.added_items.map((x, i) => <div key={i} className="text-emerald-700">+ {x}</div>)
                    )}
                  </div>
                </div>
              )}
            </div>
          ))}
        </div>
      )}
    </div>
  );
}

export default function CompareAndImpactPage() {
  const params = useParams<{ id: string }>();
  const projectId = params.id;

  const [project, setProject] = useState<ProjectSummary | null>(null);
  const [compare, setCompare] = useState<VersionCompareData | null>(null);
  const [impacts, setImpacts] = useState<ChangeImpactRecord[]>([]);
  const [updatedRequest, setUpdatedRequest] = useState("");
  const [fromVer, setFromVer] = useState<number | undefined>(undefined);
  const [toVer, setToVer] = useState<number | undefined>(undefined);
  const [expandedEvidence, setExpandedEvidence] = useState<Record<string, boolean>>({});
  const [loading, setLoading] = useState(true);
  const [runningImpact, setRunningImpact] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [notice, setNotice] = useState<string | null>(null);

  useEffect(() => {
    let active = true;
    Promise.all([
      api.getProject(projectId),
      api.compareVersions(projectId),
      api.listImpactRecords(projectId),
    ])
      .then(([proj, cmp, imps]) => {
        if (!active) return;
        setProject(proj);
        setCompare(cmp);
        setImpacts(imps);
        setUpdatedRequest((prev) => prev || proj.raw_request);
      })
      .catch((err) => {
        if (active) setError(err instanceof Error ? err.message : "Failed to load version comparison.");
      })
      .finally(() => {
        if (active) setLoading(false);
      });
    return () => {
      active = false;
    };
  }, [projectId]);

  const handleVersionChange = async (nextFrom?: number, nextTo?: number) => {
    setFromVer(nextFrom);
    setToVer(nextTo);
    try {
      const cmp = await api.compareVersions(projectId, nextFrom, nextTo);
      setCompare(cmp);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Comparison failed.");
    }
  };

  const handleRunImpact = async (e: React.FormEvent) => {
    e.preventDefault();
    if (updatedRequest.trim().length < 10) {
      setError("Please enter at least 10 characters for updated client request.");
      return;
    }
    setRunningImpact(true);
    setError(null);
    setNotice(null);
    try {
      const rec = await api.runImpactAnalysis(projectId, {
        updated_request: updatedRequest.trim(),
        apply_to_project: false,
      });
      setImpacts((prev) => [rec, ...prev]);
      setNotice("Dependency-aware Change Impact Analysis completed. Review affected sections before updating Scope or Proposal.");
    } catch (err) {
      setError(err instanceof Error ? err.message : "Impact analysis failed.");
    } finally {
      setRunningImpact(false);
    }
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
      <div className="space-y-8">
        <div>
          <h1 className="text-2xl font-bold text-[#102449]">Version Comparison &amp; Change Impact Analysis</h1>
          <p className="text-sm text-[#60738F]">
            Compare requirement, brief, scope, and proposal versions side-by-side and simulate dependency-aware requirement changes without inventing cost or effort estimates.
          </p>
        </div>

        <ErrorBanner message={error} onDismiss={() => setError(null)} />
        <SuccessBanner message={notice} onDismiss={() => setNotice(null)} />

        {/* Change Impact Analyzer */}
        <form onSubmit={handleRunImpact} className="rounded-3xl border border-[#DCEAF5] bg-white p-6 shadow-xs space-y-4">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <h2 className="text-base font-bold text-[#102449] flex items-center gap-2">
              <Sparkles className="w-4 h-4 text-[#087E98]" /> Requirement Change Impact Analyzer
            </h2>
            <span className="rounded-full bg-amber-50 border border-amber-200 px-3 py-0.5 text-[11px] font-semibold text-amber-800">
              Effort: Requires human estimation
            </span>
          </div>
          <p className="text-xs text-[#60738F]">
            Modify the request below (for example: changing &ldquo;five pages&rdquo; to &ldquo;ten pages&rdquo;) to inspect impacted Brief, Scope, and Proposal sections.
          </p>
          <textarea
            rows={4}
            value={updatedRequest}
            onChange={(e) => setUpdatedRequest(e.target.value)}
            className="w-full rounded-2xl border border-[#DCEAF5] bg-[#F8FBFF] p-3.5 text-sm text-[#102449] focus:border-[#06C8D8] focus:outline-none"
          />
          <button
            type="submit"
            disabled={runningImpact}
            className="inline-flex items-center gap-2 rounded-xl bg-gradient-to-r from-[#06C8D8] to-[#087E98] px-5 py-2.5 text-sm font-semibold text-white shadow-sm hover:opacity-95 disabled:opacity-50"
          >
            {runningImpact ? <Loader2 className="w-4 h-4 animate-spin" /> : <GitCompare className="w-4 h-4" />}
            Run Change Impact Analysis
          </button>

          {impacts.length > 0 && (
            <div className="space-y-3 pt-2 border-t border-[#DCEAF5]">
              {impacts.slice(0, 3).map((rec) => (
                <div key={rec.id} className="rounded-2xl border border-[#DCEAF5] bg-[#F8FBFF] p-4 space-y-3 text-xs">
                  <div className="flex flex-wrap items-center justify-between gap-2">
                    <span className="font-bold text-[#102449]">{rec.summary.overview}</span>
                    <span className="text-[#60738F]">{new Date(rec.created_at).toLocaleString()}</span>
                  </div>
                  <div className="grid grid-cols-1 md:grid-cols-3 gap-3">
                    <div className="rounded-xl bg-white p-3 border border-[#DCEAF5]">
                      <div className="font-semibold text-[#087E98] mb-1">Affected Brief Sections</div>
                      <div>{rec.summary.affected_brief_sections.join(", ") || "None"}</div>
                    </div>
                    <div className="rounded-xl bg-white p-3 border border-[#DCEAF5]">
                      <div className="font-semibold text-[#087E98] mb-1">Affected Scope Areas</div>
                      <div>{rec.summary.affected_scope_areas.join(", ") || "None"}</div>
                    </div>
                    <div className="rounded-xl bg-white p-3 border border-[#DCEAF5]">
                      <div className="font-semibold text-[#087E98] mb-1">Proposal Sections Needing Revision</div>
                      <div>{rec.summary.affected_proposal_sections.join(", ") || "None"}</div>
                    </div>
                  </div>
                  {rec.summary.items.map((item, idx) => (
                    <div key={`${rec.id}-${idx}`} className="rounded-xl bg-white p-3 border border-[#DCEAF5] space-y-1">
                      <div className="flex flex-wrap items-center gap-2">
                        <span className="font-mono font-semibold text-[#087E98]">{item.code}</span>
                        <span className="rounded-md bg-amber-50 border border-amber-200 px-2 py-0.5 font-semibold text-amber-800">
                          {item.change_type}
                        </span>
                        <span className="font-semibold text-[#102449]">{item.title}</span>
                      </div>
                      {item.original_summary && <div className="text-red-700">Original: {item.original_summary}</div>}
                      {item.updated_summary && <div className="text-emerald-700">Updated: {item.updated_summary}</div>}
                      <div className="text-[#60738F]">
                        Workload Impact: <strong>{item.workload_impact}</strong> · Client Approval &amp; Human Review Required
                      </div>
                    </div>
                  ))}
                </div>
              ))}
            </div>
          )}
        </form>

        {/* Requirement Snapshot Comparison */}
        <section className="rounded-3xl border border-[#DCEAF5] bg-white p-6 shadow-xs space-y-4">
          <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3">
            <h2 className="text-base font-bold text-[#102449] flex items-center gap-2">
              <GitCompare className="w-4 h-4 text-[#087E98]" /> Requirement Version Comparison
            </h2>
            {compare && compare.requirement_versions.length > 0 && (
              <div className="flex flex-wrap items-center gap-2 text-xs">
                <select
                  value={fromVer ?? compare.from_req_version ?? ""}
                  onChange={(e) => handleVersionChange(Number(e.target.value), toVer ?? compare.to_req_version ?? undefined)}
                  className="rounded-xl border border-[#DCEAF5] bg-[#F8FBFF] px-3 py-1.5"
                >
                  {compare.requirement_versions.map((rv) => (
                    <option key={rv.id} value={rv.version_number}>
                      From v{rv.version_number} ({rv.trigger_event})
                    </option>
                  ))}
                </select>
                <span className="text-[#60738F]">→</span>
                <select
                  value={toVer ?? compare.to_req_version ?? ""}
                  onChange={(e) => handleVersionChange(fromVer ?? compare.from_req_version ?? undefined, Number(e.target.value))}
                  className="rounded-xl border border-[#DCEAF5] bg-[#F8FBFF] px-3 py-1.5"
                >
                  {compare.requirement_versions.map((rv) => (
                    <option key={rv.id} value={rv.version_number}>
                      To v{rv.version_number} ({rv.trigger_event})
                    </option>
                  ))}
                </select>
              </div>
            )}
          </div>

          {compare && (
            <>
              <div className="grid grid-cols-2 sm:grid-cols-6 gap-2.5 text-center text-xs">
                <div className="rounded-xl bg-emerald-50 border border-emerald-200 p-3">
                  <div className="text-lg font-bold text-emerald-700">{compare.added_requirements.length}</div>
                  <div className="text-emerald-800">Added</div>
                </div>
                <div className="rounded-xl bg-red-50 border border-red-200 p-3">
                  <div className="text-lg font-bold text-red-700">{compare.removed_requirements.length}</div>
                  <div className="text-red-800">Removed</div>
                </div>
                <div className="rounded-xl bg-amber-50 border border-amber-200 p-3">
                  <div className="text-lg font-bold text-amber-700">{compare.modified_requirements.length}</div>
                  <div className="text-amber-800">Modified</div>
                </div>
                <div className="rounded-xl bg-slate-50 border border-slate-200 p-3">
                  <div className="text-lg font-bold text-[#102449]">{compare.unchanged_requirements.length}</div>
                  <div className="text-[#60738F]">Unchanged</div>
                </div>
                <div className="rounded-xl bg-cyan-50 border border-cyan-200 p-3">
                  <div className="text-lg font-bold text-[#087E98]">{compare.resolved_ambiguities.length}</div>
                  <div className="text-[#087E98]">Resolved</div>
                </div>
                <div className="rounded-xl bg-red-50 border border-red-200 p-3">
                  <div className="text-lg font-bold text-red-700">{compare.newly_introduced_conflicts.length}</div>
                  <div className="text-red-800">New Conflicts</div>
                </div>
              </div>

              <div className="space-y-3">
                {[
                  ...compare.added_requirements,
                  ...compare.removed_requirements,
                  ...compare.modified_requirements,
                ].map((d) => (
                  <div key={`${d.code}-${d.change_type}`} className="rounded-2xl border border-[#DCEAF5] bg-[#F8FBFF] p-4 text-xs space-y-2">
                    <div className="flex flex-wrap items-center justify-between gap-2">
                      <div className="flex flex-wrap items-center gap-2">
                        <span className="font-mono font-semibold text-[#087E98]">{d.code}</span>
                        <span
                          className={`rounded-full px-2 py-0.5 font-semibold border ${
                            d.change_type === "ADDED"
                              ? "bg-emerald-50 text-emerald-700 border-emerald-200"
                              : d.change_type === "REMOVED"
                                ? "bg-red-50 text-red-700 border-red-200"
                                : "bg-amber-50 text-amber-700 border-amber-200"
                          }`}
                        >
                          {d.change_type}
                        </span>
                        {d.resolved_ambiguity && (
                          <span className="rounded-full bg-cyan-50 border border-cyan-200 px-2 py-0.5 font-semibold text-[#087E98]">
                            Ambiguity Resolved
                          </span>
                        )}
                        {d.newly_introduced_conflict && (
                          <span className="inline-flex items-center gap-1 rounded-full bg-red-50 border border-red-200 px-2 py-0.5 font-semibold text-red-700">
                            <ShieldAlert className="w-3 h-3" /> Conflict Introduced
                          </span>
                        )}
                        <strong className="text-sm text-[#102449]">{d.title}</strong>
                      </div>
                      {d.source_evidence && (
                        <button
                          type="button"
                          onClick={() =>
                            setExpandedEvidence((prev) => ({ ...prev, [d.code]: !prev[d.code] }))
                          }
                          className="rounded-lg border border-[#DCEAF5] bg-white px-2.5 py-1 font-medium text-[#087E98]"
                        >
                          {expandedEvidence[d.code] ? "Hide Evidence" : "Source Evidence"}
                        </button>
                      )}
                    </div>

                    {d.changed_fields.length > 0 && d.previous && d.current && (
                      <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
                        <div className="rounded-xl bg-white p-3 border border-[#DCEAF5]">
                          <div className="font-semibold text-[#60738F] mb-1">Previous ({String(d.previous.status)})</div>
                          <div>{String(d.previous.description || "")}</div>
                        </div>
                        <div className="rounded-xl bg-white p-3 border border-[#DCEAF5]">
                          <div className="font-semibold text-[#087E98] mb-1">Current ({String(d.current.status)})</div>
                          <div>{String(d.current.description || "")}</div>
                        </div>
                      </div>
                    )}

                    {expandedEvidence[d.code] && d.source_evidence && (
                      <div className="rounded-xl bg-white p-3 border border-[#BDEFF5] italic text-[#102449]">
                        Original Source Evidence: &ldquo;{d.source_evidence}&rdquo;
                      </div>
                    )}
                  </div>
                ))}

                {compare.added_requirements.length +
                  compare.removed_requirements.length +
                  compare.modified_requirements.length ===
                  0 && (
                  <div className="rounded-2xl border border-dashed border-[#DCEAF5] p-6 text-center text-xs text-[#60738F] flex items-center justify-center gap-2">
                    <AlertTriangle className="w-4 h-4 text-[#087E98]" />
                    No requirement differences between selected versions yet. Edit a requirement or validate client answers to generate v2.
                  </div>
                )}
              </div>
            </>
          )}
        </section>

        {compare && (
          <div className="space-y-5">
            <SectionDiffList title="Project Brief Comparison (Previous vs Latest)" sections={compare.brief_comparison} />
            <SectionDiffList title="Project Scope Comparison (Previous vs Revised)" sections={compare.scope_comparison} />
            <SectionDiffList title="Project Proposal Comparison (Previous vs Latest)" sections={compare.proposal_comparison} />
          </div>
        )}
      </div>
    </AppShell>
  );
}
