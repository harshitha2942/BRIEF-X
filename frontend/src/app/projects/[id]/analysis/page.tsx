"use client";

import React, { useCallback, useEffect, useMemo, useState } from "react";
import Link from "next/link";
import { useParams } from "next/navigation";
import {
  AlertTriangle,
  ArrowRight,
  Loader2,
  Search,
  ShieldCheck,
  Sparkles,
} from "lucide-react";
import { AppShell } from "@/components/AppShell";
import { CompletenessIndicator } from "@/components/CompletenessIndicator";
import { ErrorBanner, SuccessBanner } from "@/components/FeedbackBanner";
import { DetailWorkspaceSkeleton } from "@/components/Skeletons";
import { RequirementCard } from "@/components/RequirementCard";
import { api } from "@/lib/api";
import type { AnalysisData, RequirementStatus, ReviewerCommentItem } from "@/types/briefready";

const FILTER_TABS: Array<{ key: "ALL" | RequirementStatus; label: string }> = [
  { key: "ALL", label: "All" },
  { key: "CONFIRMED", label: "Confirmed" },
  { key: "MISSING", label: "Missing" },
  { key: "AMBIGUOUS", label: "Unclear" },
  { key: "CONFLICTING", label: "Conflicting" },
];

export default function ProjectAnalysisPage() {
  const params = useParams<{ id: string }>();
  const projectId = params.id;

  const [data, setData] = useState<AnalysisData | null>(null);
  const [comments, setComments] = useState<ReviewerCommentItem[]>([]);
  const [filter, setFilter] = useState<"ALL" | RequirementStatus>("ALL");
  const [search, setSearch] = useState("");
  const [loading, setLoading] = useState(true);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [notice, setNotice] = useState<string | null>(null);

  const loadAnalysis = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const [res, comms] = await Promise.all([api.getAnalysis(projectId), api.listComments(projectId)]);
      setData(res);
      setComments(comms);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load analysis.");
    } finally {
      setLoading(false);
    }
  }, [projectId]);

  useEffect(() => {
    let active = true;
    Promise.all([api.getAnalysis(projectId), api.listComments(projectId)])
      .then(([res, comms]) => {
        if (active) {
          setData(res);
          setComments(comms);
        }
      })
      .catch((err) => {
        if (active) setError(err instanceof Error ? err.message : "Failed to load analysis.");
      })
      .finally(() => {
        if (active) setLoading(false);
      });
    return () => {
      active = false;
    };
  }, [projectId]);

  const hasRequirements = Boolean(data?.requirements.length);

  const handleAnalyze = useCallback(async () => {
    setBusy(true);
    setError(null);
    setNotice(null);
    try {
      const res = await api.analyzeProject(projectId, hasRequirements);
      setData(res);
      setNotice("Analysis completed and validated.");
    } catch (err) {
      setError(err instanceof Error ? err.message : "Analysis failed.");
    } finally {
      setBusy(false);
    }
  }, [hasRequirements, projectId]);

  const handleValidate = useCallback(async () => {
    setBusy(true);
    setError(null);
    setNotice(null);
    try {
      const val = await api.validateProject(projectId);
      await loadAnalysis();
      setNotice(
        `Deterministic validation finished (${val.findings.length} finding(s), completeness ${val.completeness.score}%).`
      );
    } catch (err) {
      setError(err instanceof Error ? err.message : "Validation failed.");
    } finally {
      setBusy(false);
    }
  }, [loadAnalysis, projectId]);

  const handleUpdateRequirement = useCallback(
    async (
      requirementId: string,
      payload: {
        title?: string;
        description?: string;
        status?: RequirementStatus;
        human_review_status?: string;
        decision_note?: string;
      }
    ) => {
      setError(null);
      const updated = await api.updateRequirement(requirementId, payload);
      setNotice(`Saved review decision for ${updated.code}.`);
      await loadAnalysis();
    },
    [loadAnalysis]
  );

  const handleAddComment = useCallback(
    async (requirementId: string, commentText: string, sourceQuote?: string) => {
      setError(null);
      const created = await api.createComment(projectId, {
        requirement_id: requirementId,
        comment_text: commentText,
        source_quote: sourceQuote,
      });
      setComments((prev) => [created, ...prev]);
    },
    [projectId]
  );

  const handleToggleComment = useCallback(
    async (commentId: string, nextStatus: "OPEN" | "RESOLVED") => {
      const updated = await api.updateComment(commentId, nextStatus);
      setComments((prev) => prev.map((c) => (c.id === commentId ? updated : c)));
    },
    []
  );

  const filteredRequirements = useMemo(() => {
    if (!data) return [];
    return data.requirements.filter((req) => {
      if (filter !== "ALL" && req.status !== filter) return false;
      if (search.trim()) {
        const q = search.trim().toLowerCase();
        return (
          req.title.toLowerCase().includes(q) ||
          req.description.toLowerCase().includes(q) ||
          req.code.toLowerCase().includes(q) ||
          (req.source_evidence || "").toLowerCase().includes(q)
        );
      }
      return true;
    });
  }, [data, filter, search]);

  if (loading) {
    return (
      <AppShell projectId={projectId}>
        <DetailWorkspaceSkeleton />
      </AppShell>
    );
  }

  return (
    <AppShell projectId={projectId} projectTitle={data?.project.title}>
      <div className="space-y-6">
        <div className="flex flex-col md:flex-row md:items-center justify-between gap-4">
          <div>
            <h1 className="text-2xl font-bold text-[#31372B]">
              Requirement Analysis &amp; Review
            </h1>
            <p className="text-sm text-[#5E6556]">
              Review AI-extracted requirements, verify source evidence spans, and record human decisions.
            </p>
          </div>
          <div className="flex flex-wrap items-center gap-2.5">
            <button
              type="button"
              disabled={busy}
              onClick={handleAnalyze}
              className="inline-flex items-center gap-2 rounded-xl bg-[#31372B] hover:bg-[#23281F] px-4 py-2 text-xs sm:text-sm font-semibold text-[#FAF7EE] shadow-sm transition disabled:opacity-50"
            >
              {busy ? <Loader2 className="w-4 h-4 animate-spin" /> : <Sparkles className="w-4 h-4" />}
              {data?.requirements.length ? "Re-run Analysis" : "Run Analysis"}
            </button>
            <button
              type="button"
              disabled={busy || !data?.requirements.length}
              onClick={handleValidate}
              className="inline-flex items-center gap-2 rounded-xl border border-[#D6CFBC] bg-[#FFFFFF] px-4 py-2 text-xs sm:text-sm font-semibold text-[#31372B] hover:border-[#31372B] disabled:opacity-50"
            >
              <ShieldCheck className="w-4 h-4 text-[#31372B]" /> Re-run Validation
            </button>
            <Link
              href={`/projects/${projectId}/clarifications`}
              className="inline-flex items-center gap-1.5 rounded-xl border border-[#DCD0B2] bg-[#F4EFE0] px-4 py-2 text-xs sm:text-sm font-semibold text-[#5C4E32] hover:bg-[#EAE3CE]"
            >
              Clarifications ({data?.questions.filter((q) => q.status === "OPEN").length || 0}){" "}
              <ArrowRight className="w-4 h-4" />
            </Link>
          </div>
        </div>

        <ErrorBanner message={error} onDismiss={() => setError(null)} />
        <SuccessBanner message={notice} onDismiss={() => setNotice(null)} />

        {data && <CompletenessIndicator breakdown={data.validation.completeness} />}

        {data && data.validation.findings.length > 0 && (
          <div className="rounded-2xl border border-[#DCD0B2] bg-[#F4EFE0] p-4 space-y-2">
            <div className="flex items-center gap-2 text-sm font-semibold text-[#5C4E32]">
              <AlertTriangle className="w-4 h-4" />
              Deterministic Validation Findings ({data.validation.findings.length})
            </div>
            <ul className="space-y-1.5 text-xs text-[#31372B]">
              {data.validation.findings.map((f, idx) => (
                <li key={`${f.rule}-${idx}`} className="flex items-start gap-2">
                  <span className="font-mono text-[11px] font-semibold text-[#31372B] shrink-0">
                    [{f.rule}]
                  </span>
                  <span>{f.message}</span>
                </li>
              ))}
            </ul>
          </div>
        )}

        <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3">
          <div className="flex flex-wrap gap-2">
            {FILTER_TABS.map((tab) => (
              <button
                key={tab.key}
                type="button"
                onClick={() => setFilter(tab.key)}
                className={`rounded-xl px-3.5 py-1.5 text-xs font-semibold transition border ${
                  filter === tab.key
                    ? "border-[#31372B] bg-[#31372B] text-[#FAF7EE]"
                    : "border-[#E2DCCB] bg-[#FFFFFF] text-[#5E6556] hover:border-[#31372B] hover:text-[#31372B]"
                }`}
              >
                {tab.label}
              </button>
            ))}
          </div>

          <div className="relative w-full sm:w-72">
            <Search className="w-4 h-4 text-[#5E6556] absolute left-3 top-1/2 -translate-y-1/2" />
            <input
              value={search}
              onChange={(e) => setSearch(e.target.value)}
              placeholder="Search requirements or evidence..."
              className="w-full rounded-xl border border-[#D6CFBC] bg-[#FFFFFF] pl-9 pr-3 py-2 text-xs text-[#31372B] placeholder-[#5E6556]/70 focus:border-[#31372B] focus:outline-none"
            />
          </div>
        </div>

        {filteredRequirements.length === 0 ? (
          <div className="rounded-2xl border border-dashed border-[#D6CFBC] bg-[#FFFFFF] p-10 text-center text-sm text-[#5E6556]">
            {data?.requirements.length
              ? "No requirements match your active filter/search."
              : "No requirements extracted yet. Click 'Run Analysis' to analyze this request."}
          </div>
        ) : (
          <div className="space-y-4">
            {filteredRequirements.map((req) => (
              <RequirementCard
                key={req.id}
                requirement={req}
                rawRequest={data?.project.raw_request}
                comments={comments.filter((c) => c.requirement_id === req.id)}
                onAddComment={handleAddComment}
                onToggleComment={handleToggleComment}
                onUpdate={handleUpdateRequirement}
              />
            ))}
          </div>
        )}
      </div>
    </AppShell>
  );
}
