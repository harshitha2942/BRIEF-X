"use client";

import React, { useCallback, useEffect, useState } from "react";
import Link from "next/link";
import { useParams, useRouter } from "next/navigation";
import {
  Briefcase,
  FileText,
  History,
  Layers,
  Loader2,
  MessageSquareMore,
  SearchCheck,
  ShieldCheck,
  Sparkles,
} from "lucide-react";
import { AppShell } from "@/components/AppShell";
import { CompletenessIndicator } from "@/components/CompletenessIndicator";
import { ErrorBanner, SuccessBanner } from "@/components/FeedbackBanner";
import { DetailWorkspaceSkeleton } from "@/components/Skeletons";
import { ProjectStatusBadge } from "@/components/StatusBadge";
import { api } from "@/lib/api";
import type { AnalysisData, CompletenessBreakdown, ProjectSummary } from "@/types/briefready";

export default function ProjectOverviewPage() {
  const params = useParams<{ id: string }>();
  const router = useRouter();
  const projectId = params.id;

  const [project, setProject] = useState<ProjectSummary | null>(null);
  const [analysis, setAnalysis] = useState<AnalysisData | null>(null);
  const [loading, setLoading] = useState(true);
  const [running, setRunning] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [notice, setNotice] = useState<string | null>(null);

  const loadData = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const [proj, ana] = await Promise.all([
        api.getProject(projectId),
        api.getAnalysis(projectId),
      ]);
      setProject(proj);
      setAnalysis(ana);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load project.");
    } finally {
      setLoading(false);
    }
  }, [projectId]);

  useEffect(() => {
    let active = true;
    Promise.all([api.getProject(projectId), api.getAnalysis(projectId)])
      .then(([proj, ana]) => {
        if (active) {
          setProject(proj);
          setAnalysis(ana);
        }
      })
      .catch((err) => {
        if (active) setError(err instanceof Error ? err.message : "Failed to load project.");
      })
      .finally(() => {
        if (active) setLoading(false);
      });
    return () => {
      active = false;
    };
  }, [projectId]);

  const hasRequirements = Boolean(analysis?.requirements.length);

  const handleAnalyze = useCallback(async () => {
    setRunning(true);
    setError(null);
    setNotice(null);
    try {
      const res = await api.analyzeProject(projectId, hasRequirements);
      setAnalysis(res);
      setProject(res.project);
      setNotice("AI requirement analysis completed and validated.");
    } catch (err) {
      setError(err instanceof Error ? err.message : "Analysis failed.");
      await loadData();
    } finally {
      setRunning(false);
    }
  }, [hasRequirements, loadData, projectId]);

  const handleValidate = useCallback(async () => {
    setRunning(true);
    setError(null);
    setNotice(null);
    try {
      const val = await api.validateProject(projectId);
      setNotice(
        `Validation complete: ${val.updated_requirements_count} requirement(s) updated. Completeness score: ${val.completeness.score}%.`
      );
      await loadData();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Validation failed.");
    } finally {
      setRunning(false);
    }
  }, [loadData, projectId]);

  if (loading) {
    return (
      <AppShell projectId={projectId}>
        <DetailWorkspaceSkeleton />
      </AppShell>
    );
  }

  if (!project) {
    return (
      <AppShell>
        <ErrorBanner message={error || "Request not found."} />
      </AppShell>
    );
  }

  const breakdown =
    analysis?.validation.completeness ||
    ({
      score: project.completeness_score,
      total_requirements: 0,
      confirmed_count: project.requirement_counts?.CONFIRMED || 0,
      missing_count: project.requirement_counts?.MISSING || 0,
      ambiguous_count: project.requirement_counts?.AMBIGUOUS || 0,
      conflicting_count: project.requirement_counts?.CONFLICTING || 0,
      needs_review_count: 0,
      open_questions_count: project.open_questions_count || 0,
      answered_questions_count: 0,
      formula_description: "Run analysis to compute deterministic completeness score.",
      penalties: {},
    } as CompletenessBreakdown);

  return (
    <AppShell projectId={project.id} projectTitle={project.title}>
      <div className="space-y-6">
        <div className="flex flex-col md:flex-row md:items-center justify-between gap-4">
          <div className="space-y-1">
            <div className="flex flex-wrap items-center gap-3">
              <h1 className="text-2xl font-bold text-[#31372B]">{project.title}</h1>
              <ProjectStatusBadge status={project.status} />
            </div>
            <p className="text-xs text-[#5E6556]">
              Created {new Date(project.created_at).toLocaleString()}
            </p>
          </div>

          <div className="flex flex-wrap items-center gap-2.5">
            <button
              type="button"
              disabled={running}
              onClick={handleAnalyze}
              className="inline-flex items-center gap-2 rounded-xl bg-[#31372B] hover:bg-[#23281F] px-4 py-2 text-sm font-semibold text-[#FAF7EE] shadow-sm transition disabled:opacity-50"
            >
              {running ? <Loader2 className="w-4 h-4 animate-spin" /> : <Sparkles className="w-4 h-4" />}
              {analysis?.requirements.length ? "Re-run AI Analysis" : "Run AI Analysis"}
            </button>
            <button
              type="button"
              disabled={running || !analysis?.requirements.length}
              onClick={handleValidate}
              className="inline-flex items-center gap-2 rounded-xl border border-[#D6CFBC] bg-[#FFFFFF] px-4 py-2 text-sm font-semibold text-[#31372B] hover:border-[#31372B] transition disabled:opacity-50"
            >
              <ShieldCheck className="w-4 h-4 text-[#31372B]" /> Run Validation
            </button>
          </div>
        </div>

        <ErrorBanner message={error || project.last_error} onDismiss={() => setError(null)} />
        <SuccessBanner message={notice} onDismiss={() => setNotice(null)} />

        <CompletenessIndicator breakdown={breakdown} />

        {/* Workflow Navigation Cards */}
        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-4">
          <Link
            href={`/projects/${project.id}/analysis`}
            className="rounded-2xl border border-[#E2DCCB] bg-[#FFFFFF] p-5 hover:border-[#31372B] shadow-xs transition space-y-2"
          >
            <SearchCheck className="w-5 h-5 text-[#31372B]" />
            <div className="font-semibold text-[#31372B]">Requirement Review</div>
            <p className="text-xs text-[#5E6556]">
              Inspect {analysis?.requirements.length || 0} requirements, evidence spans, and approve findings.
            </p>
          </Link>

          <Link
            href={`/projects/${project.id}/clarifications`}
            className="rounded-2xl border border-[#E2DCCB] bg-[#FFFFFF] p-5 hover:border-[#31372B] shadow-xs transition space-y-2"
          >
            <MessageSquareMore className="w-5 h-5 text-[#31372B]" />
            <div className="font-semibold text-[#31372B]">Clarification Questions</div>
            <p className="text-xs text-[#5E6556]">
              Answer {project.open_questions_count} open question(s) and re-run validation.
            </p>
          </Link>

          <Link
            href={`/projects/${project.id}/brief`}
            className="rounded-2xl border border-[#E2DCCB] bg-[#FFFFFF] p-5 hover:border-[#31372B] shadow-xs transition space-y-2"
          >
            <FileText className="w-5 h-5 text-[#31372B]" />
            <div className="font-semibold text-[#31372B]">Project Brief &amp; Export</div>
            <p className="text-xs text-[#5E6556]">
              Edit 13-section brief, approve version, and download PDF or DOCX.
            </p>
          </Link>

          <Link
            href={`/projects/${project.id}/scope`}
            className="rounded-2xl border border-[#E2DCCB] bg-[#FFFFFF] p-5 hover:border-[#31372B] shadow-xs transition space-y-2"
          >
            <Layers className="w-5 h-5 text-[#31372B]" />
            <div className="font-semibold text-[#31372B]">Project Scope Generator</div>
            <p className="text-xs text-[#5E6556]">
              Organize approved requirements into Included, Excluded, and AI-suggested Additional Requirements.
            </p>
          </Link>

          <Link
            href={`/projects/${project.id}/proposal`}
            className="rounded-2xl border border-[#E2DCCB] bg-[#FFFFFF] p-5 hover:border-[#31372B] shadow-xs transition space-y-2"
          >
            <Briefcase className="w-5 h-5 text-[#31372B]" />
            <div className="font-semibold text-[#31372B]">Proposal Generator</div>
            <p className="text-xs text-[#5E6556]">
              Build an editable 15-section client proposal from approved brief &amp; scope and export PDF.
            </p>
          </Link>

          <Link
            href={`/projects/${project.id}/history`}
            className="rounded-2xl border border-[#E2DCCB] bg-[#FFFFFF] p-5 hover:border-[#31372B] shadow-xs transition space-y-2"
          >
            <History className="w-5 h-5 text-[#31372B]" />
            <div className="font-semibold text-[#31372B]">Versions &amp; Decisions</div>
            <p className="text-xs text-[#5E6556]">
              Inspect immutable brief versions, human decision log, and audit trail.
            </p>
          </Link>
        </div>

        {/* Original vs Normalized Source */}
        <div className="grid grid-cols-1 lg:grid-cols-2 gap-5">
          <div className="rounded-2xl border border-[#E2DCCB] bg-[#FFFFFF] p-5 shadow-xs space-y-2">
            <h2 className="text-sm font-semibold text-[#31372B]">Original Client Request</h2>
            <p className="text-sm text-[#5E6556] whitespace-pre-wrap leading-relaxed">
              {project.raw_request}
            </p>
          </div>
          <div className="rounded-2xl border border-[#E2DCCB] bg-[#FFFFFF] p-5 shadow-xs space-y-2">
            <h2 className="text-sm font-semibold text-[#31372B]">Normalized Request</h2>
            <p className="text-sm text-[#5E6556] whitespace-pre-wrap leading-relaxed">
              {project.normalized_request || "Not normalized yet. Run AI analysis to normalize."}
            </p>
          </div>
        </div>

        <div className="flex justify-end">
          <button
            type="button"
            onClick={() => router.push("/projects")}
            className="text-xs font-medium text-[#31372B] hover:underline"
          >
            Back to My Requests
          </button>
        </div>
      </div>
    </AppShell>
  );
}
