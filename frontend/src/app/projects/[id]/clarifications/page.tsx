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
            <h1 className="text-2xl font-bold text-[#31372B]">Clarification Questions</h1>
            <p className="text-sm text-[#5E6556]">
              Prioritized by scope, cost, dependency, and delivery impact. Answer questions and re-run validation to update requirement statuses.
            </p>
          </div>
          <div className="flex flex-wrap items-center gap-2.5">
            <button
              type="button"
              disabled={validating || questions.length === 0}
              onClick={handleRevalidate}
              className="inline-flex items-center gap-2 rounded-xl bg-[#31372B] hover:bg-[#23281F] px-4 py-2 text-xs sm:text-sm font-semibold text-[#FAF7EE] shadow-sm transition disabled:opacity-50"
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
              className="inline-flex items-center gap-1.5 rounded-xl border border-[#D6CFBC] bg-[#FFFFFF] px-4 py-2 text-xs sm:text-sm font-semibold text-[#31372B] hover:border-[#31372B]"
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
                  ? "border-[#31372B] bg-[#31372B] text-[#FAF7EE]"
                  : "border-[#E2DCCB] bg-[#FFFFFF] text-[#5E6556] hover:border-[#31372B] hover:text-[#31372B]"
              }`}
            >
              {st}
            </button>
          ))}
        </div>

        {filtered.length === 0 ? (
          <div className="rounded-2xl border border-dashed border-[#D6CFBC] bg-[#FFFFFF] p-10 text-center text-sm text-[#5E6556]">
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
