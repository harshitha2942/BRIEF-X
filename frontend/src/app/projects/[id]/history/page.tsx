"use client";

import React, { useEffect, useState } from "react";
import { useParams } from "next/navigation";
import { Activity, Clock, GitCommitHorizontal } from "lucide-react";
import { AppShell } from "@/components/AppShell";
import { ExportControls } from "@/components/ExportControls";
import { ErrorBanner } from "@/components/FeedbackBanner";
import { DetailWorkspaceSkeleton } from "@/components/Skeletons";
import { BriefApprovalBadge } from "@/components/StatusBadge";
import { api } from "@/lib/api";
import type { ProjectHistory, ProjectSummary } from "@/types/briefready";

export default function ProjectHistoryPage() {
  const params = useParams<{ id: string }>();
  const projectId = params.id;

  const [project, setProject] = useState<ProjectSummary | null>(null);
  const [history, setHistory] = useState<ProjectHistory | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    let active = true;
    Promise.all([api.getProject(projectId), api.getHistory(projectId)])
      .then(([proj, hist]) => {
        if (active) {
          setProject(proj);
          setHistory(hist);
        }
      })
      .catch((err) => {
        if (active) setError(err instanceof Error ? err.message : "Failed to load history.");
      })
      .finally(() => {
        if (active) setLoading(false);
      });
    return () => {
      active = false;
    };
  }, [projectId]);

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
          <h1 className="text-2xl font-bold text-[#102449]">
            Version History &amp; Decision Log
          </h1>
          <p className="text-sm text-[#60738F]">
            Every approved revision creates an immutable version alongside traceable human decisions and activity records.
          </p>
        </div>

        <ErrorBanner message={error} onDismiss={() => setError(null)} />

        <section className="space-y-3">
          <h2 className="flex items-center gap-2 text-base font-semibold text-[#102449]">
            <GitCommitHorizontal className="w-4 h-4 text-[#087E98]" />
            Brief Versions ({history?.brief_versions.length || 0})
          </h2>

          {!history?.brief_versions.length ? (
            <div className="rounded-2xl border border-dashed border-[#DCEAF5] bg-white p-6 text-xs text-[#60738F]">
              No brief versions created yet.
            </div>
          ) : (
            <div className="space-y-3">
              {history.brief_versions.map((ver) => (
                <div
                  key={ver.id}
                  className="rounded-2xl border border-[#DCEAF5] bg-white p-5 shadow-xs flex flex-col md:flex-row md:items-center justify-between gap-4"
                >
                  <div className="space-y-1.5">
                    <div className="flex flex-wrap items-center gap-2.5">
                      <span className="font-mono text-sm font-bold text-[#087E98]">
                        v{ver.version_number}
                      </span>
                      <BriefApprovalBadge status={ver.approval_status} />
                      <span className="text-xs text-[#60738F]">
                        {new Date(ver.created_at).toLocaleString()}
                      </span>
                    </div>
                    <p className="text-xs text-[#102449] line-clamp-2">
                      {ver.content.project_overview}
                    </p>
                    {ver.decision_note && (
                      <p className="text-xs text-[#60738F]">
                        Note: <span className="italic">{ver.decision_note}</span>
                      </p>
                    )}
                  </div>

                  <ExportControls
                    projectId={projectId}
                    version={ver.version_number}
                    onError={(msg) => setError(msg)}
                  />
                </div>
              ))}
            </div>
          )}
        </section>

        <section className="space-y-3">
          <h2 className="flex items-center gap-2 text-base font-semibold text-[#102449]">
            <Clock className="w-4 h-4 text-[#F59E0B]" />
            Human Decision Log ({history?.decisions.length || 0})
          </h2>
          {!history?.decisions.length ? (
            <div className="rounded-2xl border border-dashed border-[#DCEAF5] bg-white p-6 text-xs text-[#60738F]">
              No human review or clarification decisions recorded yet.
            </div>
          ) : (
            <div className="rounded-2xl border border-[#DCEAF5] bg-white divide-y divide-[#DCEAF5] shadow-xs">
              {history.decisions.map((dec) => (
                <div key={dec.id} className="p-4 flex flex-col sm:flex-row sm:items-center justify-between gap-2 text-xs">
                  <div className="space-y-1">
                    <div className="flex items-center gap-2">
                      <span className="font-mono font-semibold text-[#087E98]">{dec.action}</span>
                      {dec.previous_value && dec.new_value && (
                        <span className="text-[#60738F]">
                          {dec.previous_value} &rarr;{" "}
                          <strong className="text-[#102449]">{dec.new_value}</strong>
                        </span>
                      )}
                    </div>
                    {dec.note && <p className="text-[#60738F]">{dec.note}</p>}
                  </div>
                  <span className="text-[11px] text-[#60738F] shrink-0">
                    {new Date(dec.created_at).toLocaleString()}
                  </span>
                </div>
              ))}
            </div>
          )}
        </section>

        <section className="space-y-3">
          <h2 className="flex items-center gap-2 text-base font-semibold text-[#102449]">
            <Activity className="w-4 h-4 text-[#7138E8]" />
            Activity Log ({history?.audit_logs.length || 0})
          </h2>
          <div className="rounded-2xl border border-[#DCEAF5] bg-white divide-y divide-[#DCEAF5] shadow-xs">
            {(history?.audit_logs || []).map((log) => (
              <div key={log.id} className="p-4 flex flex-col sm:flex-row sm:items-center justify-between gap-2 text-xs">
                <div>
                  <span className="font-mono font-semibold text-[#7138E8] mr-2">
                    [{log.event_type}]
                  </span>
                  <span className="text-[#102449]">{log.summary}</span>
                </div>
                <span className="text-[11px] text-[#60738F] shrink-0">
                  {new Date(log.created_at).toLocaleString()}
                </span>
              </div>
            ))}
          </div>
        </section>
      </div>
    </AppShell>
  );
}
