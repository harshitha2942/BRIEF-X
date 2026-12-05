"use client";

import React, { useCallback, useEffect, useState } from "react";
import Link from "next/link";
import { useParams } from "next/navigation";
import { ArrowRight, Loader2, ShieldCheck } from "lucide-react";
import { AppShell } from "@/components/AppShell";
import { ErrorBanner, SuccessBanner } from "@/components/FeedbackBanner";
import { DetailWorkspaceSkeleton } from "@/components/Skeletons";
import { QuestionCard } from "@/components/QuestionCard";
import { api } from "@/lib/api";
import type { ProjectSummary, Question } from "@/types/briefready";

export default function ClarificationsPage() {
  const params = useParams<{ id: string }>();
  const projectId = params.id;

  const [project, setProject] = useState<ProjectSummary | null>(null);
  const [questions, setQuestions] = useState<Question[]>([]);
  const [filter, setFilter] = useState<"ALL" | "OPEN" | "ANSWERED" | "RESOLVED" | "SKIPPED">("ALL");
  const [loading, setLoading] = useState(true);
  const [validating, setValidating] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [notice, setNotice] = useState<string | null>(null);

  const loadData = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const [proj, qs] = await Promise.all([
        api.getProject(projectId),
        api.listQuestions(projectId),
      ]);
      setProject(proj);
      setQuestions(qs);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load clarification questions.");
    } finally {
      setLoading(false);
    }
  }, [projectId]);

  useEffect(() => {
    let active = true;
    Promise.all([api.getProject(projectId), api.listQuestions(projectId)])
      .then(([proj, qs]) => {
        if (active) {
          setProject(proj);
          setQuestions(qs);
        }
      })
      .catch((err) => {
        if (active)
          setError(err instanceof Error ? err.message : "Failed to load clarification questions.");
      })
      .finally(() => {
        if (active) setLoading(false);
      });
    return () => {
      active = false;
    };
  }, [projectId]);

  const handleAnswer = async (questionId: string, answer: string, skip: boolean) => {
    setError(null);
    setNotice(null);
    try {
      const updated = await api.answerQuestion(questionId, answer, skip);
      setQuestions((prev) => prev.map((q) => (q.id === questionId ? updated : q)));
      setNotice(
        skip
          ? "Optional question marked as skipped."
          : "Answer saved. Click 'Re-run Validation' to promote resolved requirements."
      );
    } catch (err) {
      setError(err instanceof Error ? err.message : "Could not save answer.");
    }
  };

  const handleRevalidate = async () => {
    setValidating(true);
    setError(null);
    setNotice(null);
    try {
      const res = await api.validateProject(projectId);
      await loadData();
      setNotice(
        `Validation complete! Updated ${res.updated_requirements_count} requirement(s). Completeness score is now ${res.completeness.score}%.`
      );
    } catch (err) {
      setError(err instanceof Error ? err.message : "Validation failed.");
    } finally {
      setValidating(false);
    }
  };

  const filtered = questions.filter((q) => (filter === "ALL" ? true : q.status === filter));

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
          <div>
            <h1 className="text-2xl font-bold text-[#102449]">Clarification Questions</h1>
            <p className="text-sm text-[#60738F]">
              Prioritized by scope, cost, dependency, and delivery impact. Answer questions and re-run validation to update requirement statuses.
            </p>
          </div>
          <div className="flex flex-wrap items-center gap-2.5">
            <button
              type="button"
              disabled={validating || questions.length === 0}
              onClick={handleRevalidate}
              className="inline-flex items-center gap-2 rounded-xl bg-gradient-to-r from-[#06C8D8] to-[#087E98] px-4 py-2 text-xs sm:text-sm font-semibold text-white shadow-sm hover:opacity-95 disabled:opacity-50"
            >
              {validating ? (
                <Loader2 className="w-4 h-4 animate-spin" />
              ) : (
                <ShieldCheck className="w-4 h-4" />
              )}
              Re-run Validation
            </button>
            <Link
              href={`/projects/${projectId}/brief`}
              className="inline-flex items-center gap-1.5 rounded-xl border border-[#DCEAF5] bg-white px-4 py-2 text-xs sm:text-sm font-semibold text-[#102449] hover:border-[#06C8D8]"
            >
              Generate Brief <ArrowRight className="w-4 h-4" />
            </Link>
          </div>
        </div>

        <ErrorBanner message={error} onDismiss={() => setError(null)} />
        <SuccessBanner message={notice} onDismiss={() => setNotice(null)} />

        <div className="flex flex-wrap gap-2">
          {(["ALL", "OPEN", "ANSWERED", "RESOLVED", "SKIPPED"] as const).map((st) => (
            <button
              key={st}
              type="button"
              onClick={() => setFilter(st)}
              className={`rounded-xl px-3.5 py-1.5 text-xs font-semibold border transition ${
                filter === st
                  ? "border-[#06C8D8] bg-[#E6FAFC] text-[#087E98]"
                  : "border-[#DCEAF5] bg-white text-[#60738F] hover:text-[#102449]"
              }`}
            >
              {st}
            </button>
          ))}
        </div>

        {filtered.length === 0 ? (
          <div className="rounded-2xl border border-dashed border-[#DCEAF5] bg-white p-10 text-center text-sm text-[#60738F]">
            No clarification questions match this filter.
          </div>
        ) : (
          <div className="space-y-4">
            {filtered.map((q) => (
              <QuestionCard key={q.id} question={q} onSubmitAnswer={handleAnswer} />
            ))}
          </div>
        )}
      </div>
    </AppShell>
  );
}
