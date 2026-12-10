"use client";

import React, { useEffect, useState } from "react";
import dynamic from "next/dynamic";
import Link from "next/link";
import { useParams } from "next/navigation";
import { FilePlus2, History, Layers, Loader2 } from "lucide-react";
import { AppShell } from "@/components/AppShell";
import { ExportControls } from "@/components/ExportControls";
import { ErrorBanner, SuccessBanner } from "@/components/FeedbackBanner";
import { DetailWorkspaceSkeleton } from "@/components/Skeletons";
import { BriefApprovalBadge } from "@/components/StatusBadge";

const BriefEditor = dynamic(
  () => import("@/components/BriefEditor").then((m) => m.BriefEditor),
  { loading: () => <DetailWorkspaceSkeleton /> }
);
import { api, ApiError } from "@/lib/api";
import type { BriefContent, BriefVersion, ProjectSummary } from "@/types/briefready";

export default function ProjectBriefPage() {
  const params = useParams<{ id: string }>();
  const projectId = params.id;

  const [project, setProject] = useState<ProjectSummary | null>(null);
  const [brief, setBrief] = useState<BriefVersion | null>(null);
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
          const latest = await api.getBrief(projectId);
          if (active) setBrief(latest);
        } catch (err) {
          if (err instanceof ApiError && err.status === 404) {
            if (active) setBrief(null);
          } else {
            throw err;
          }
        }
      } catch (err) {
        if (active) setError(err instanceof Error ? err.message : "Failed to load brief.");
      } finally {
        if (active) setLoading(false);
      }
    })();
    return () => {
      active = false;
    };
  }, [projectId]);

  const handleGenerateInitial = async () => {
    setSaving(true);
    setError(null);
    setNotice(null);
    try {
      const created = await api.saveBrief(projectId, { regenerate: true });
      setBrief(created);
      setNotice(`Generated project brief v${created.version_number}.`);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to generate brief.");
    } finally {
      setSaving(false);
    }
  };

  const handleSaveDraft = async (content: BriefContent, note: string) => {
    setSaving(true);
    setError(null);
    setNotice(null);
    try {
      const created = await api.saveBrief(projectId, {
        content,
        approve: false,
        decision_note: note,
      });
      setBrief(created);
      setNotice(`Saved new draft version v${created.version_number}.`);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to save brief.");
    } finally {
      setSaving(false);
    }
  };

  const handleApprove = async (content: BriefContent, note: string) => {
    setSaving(true);
    setError(null);
    setNotice(null);
    try {
      const created = await api.saveBrief(projectId, {
        content,
        approve: true,
        decision_note: note,
      });
      setBrief(created);
      setNotice(`Approved brief version v${created.version_number}! Prior versions remain preserved.`);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to approve brief.");
    } finally {
      setSaving(false);
    }
  };

  const handleRegenerate = async () => {
    setSaving(true);
    setError(null);
    setNotice(null);
    try {
      const created = await api.saveBrief(projectId, {
        regenerate: true,
        decision_note: "Regenerated from latest validated requirements",
      });
      setBrief(created);
      setNotice(`Generated brief v${created.version_number} from latest validation.`);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to regenerate brief.");
    } finally {
      setSaving(false);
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
      <div className="space-y-6">
        <div className="flex flex-col md:flex-row md:items-center justify-between gap-4">
          <div className="space-y-1">
            <div className="flex flex-wrap items-center gap-3">
              <h1 className="text-2xl font-bold text-[#102449]">Project Brief</h1>
              {brief && <BriefApprovalBadge status={brief.approval_status} />}
            </div>
            <p className="text-sm text-[#60738F]">
              Unanswered clarification questions remain separated in Section 10 and never become confirmed scope silently.
            </p>
          </div>

          <div className="flex flex-wrap items-center gap-2.5">
            {brief && (
              <ExportControls
                projectId={projectId}
                version={brief.version_number}
                onError={(msg) => setError(msg)}
              />
            )}
            <Link
              href={`/projects/${projectId}/scope`}
              className="inline-flex items-center gap-1.5 rounded-xl border border-[#BDEFF5] bg-[#E6FAFC] px-3.5 py-2 text-xs sm:text-sm font-semibold text-[#087E98] hover:bg-[#D5F5FA]"
            >
              <Layers className="w-4 h-4" /> Scope Generator
            </Link>
            <Link
              href={`/projects/${projectId}/history`}
              className="inline-flex items-center gap-1.5 rounded-xl border border-[#DCEAF5] bg-white px-3.5 py-2 text-xs sm:text-sm font-semibold text-[#102449] hover:border-[#06C8D8]"
            >
              <History className="w-4 h-4 text-[#60738F]" /> Version History
            </Link>
          </div>
        </div>

        <ErrorBanner message={error} onDismiss={() => setError(null)} />
        <SuccessBanner message={notice} onDismiss={() => setNotice(null)} />

        {!brief ? (
          <div className="rounded-2xl border border-dashed border-[#DCEAF5] bg-white p-10 text-center space-y-4">
            <p className="text-sm text-[#60738F]">
              No brief version has been generated yet for this project.
            </p>
            <button
              type="button"
              disabled={saving}
              onClick={handleGenerateInitial}
              className="inline-flex items-center gap-2 rounded-xl bg-gradient-to-r from-[#06C8D8] to-[#087E98] px-5 py-2.5 text-sm font-semibold text-white shadow-sm hover:opacity-95 disabled:opacity-50"
            >
              {saving ? <Loader2 className="w-4 h-4 animate-spin" /> : <FilePlus2 className="w-4 h-4" />}
              Generate Structured Project Brief
            </button>
          </div>
        ) : (
          <BriefEditor
            key={brief.id}
            initialContent={brief.content}
            versionNumber={brief.version_number}
            saving={saving}
            onSaveDraft={handleSaveDraft}
            onApprove={handleApprove}
            onRegenerate={handleRegenerate}
          />
        )}
      </div>
    </AppShell>
  );
}
