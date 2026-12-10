"use client";

import React, { useEffect, useState } from "react";
import Link from "next/link";
import {
  ArrowRight,
  Calendar,
  CheckCircle2,
  Clock,
  FileText,
  FolderOpen,
  Plus,
  Sparkles,
} from "lucide-react";
import { AppShell } from "@/components/AppShell";
import { ErrorBanner } from "@/components/FeedbackBanner";
import { DashboardSkeleton } from "@/components/Skeletons";
import { ProjectStatusBadge } from "@/components/StatusBadge";
import { api } from "@/lib/api";
import type { ProjectSummary } from "@/types/briefready";

export default function DashboardPage() {
  const [projects, setProjects] = useState<ProjectSummary[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    let active = true;
    api
      .listProjects()
      .then((data) => {
        if (active) setProjects(data);
      })
      .catch((err) => {
        if (active) setError(err instanceof Error ? err.message : "Failed to load requests.");
      })
      .finally(() => {
        if (active) setLoading(false);
      });
    return () => {
      active = false;
    };
  }, []);

  const totalRequests = projects.length;
  const completedBriefs = projects.filter(
    (p) => p.status === "BRIEF_APPROVED" || p.status === "VALIDATED"
  ).length;
  const pendingReviews = projects.filter(
    (p) =>
      p.status === "DRAFT" ||
      p.status === "ANALYZED" ||
      p.status === "NEEDS_CLARIFICATION"
  ).length;

  const recentRequests = projects.slice(0, 6);

  return (
    <AppShell>
      <div className="space-y-7">
        <ErrorBanner message={error} onDismiss={() => setError(null)} />

        {/* Hero Banner (Black Olive Surface with Floral White Typography) */}
        <section className="relative overflow-hidden rounded-3xl border border-[#252A20] bg-[#31372B] p-6 sm:p-10 text-[#FAF7EE] shadow-[0_18px_40px_-18px_rgba(49,55,43,0.34)]">
          {/* Subtle abstract curved shapes */}
          <svg
            aria-hidden="true"
            viewBox="0 0 600 300"
            className="pointer-events-none absolute -right-12 -top-10 h-72 w-auto opacity-80"
            fill="none"
          >
            <circle cx="430" cy="110" r="145" fill="#FAF7EE" fillOpacity="0.05" />
            <circle cx="490" cy="210" r="110" fill="#FAF7EE" fillOpacity="0.07" />
            <path
              d="M250 280C320 200 410 210 560 95"
              stroke="#FAF7EE"
              strokeOpacity="0.14"
              strokeWidth="2"
            />
          </svg>

          <div className="relative z-10 flex flex-col lg:flex-row lg:items-center justify-between gap-8">
            <div className="max-w-2xl space-y-4">
              <span className="inline-flex items-center gap-2 rounded-full border border-[#FAF7EE]/20 bg-[#FAF7EE]/10 px-3.5 py-1 text-xs font-semibold text-[#FAF7EE]">
                <Sparkles className="h-3.5 w-3.5 text-[#D5D0BE]" />
                AI-Powered Project Brief Generator
              </span>

              <h1 className="text-3xl sm:text-4xl font-bold tracking-tight text-[#FAF7EE]">
                Welcome to BriefReady!
              </h1>

              <p className="text-sm sm:text-base text-[#D5D0BE] leading-relaxed max-w-xl">
                Turn vague ideas into clear, complete and actionable project briefs.
              </p>

              <div className="pt-1">
                <Link
                  href="/projects/new"
                  className="inline-flex items-center gap-2 rounded-2xl bg-[#FAF7EE] hover:bg-[#EFE9D8] px-5 py-3 text-sm font-semibold text-[#31372B] shadow-md transition"
                >
                  <Plus className="h-4 w-4" />
                  Create New Request
                </Link>
              </div>
            </div>

            {/* Document with checkmark illustration */}
            <div className="hidden sm:flex items-center justify-center shrink-0">
              <svg
                viewBox="0 0 180 160"
                fill="none"
                xmlns="http://www.w3.org/2000/svg"
                className="h-36 w-40 drop-shadow-sm"
                aria-hidden="true"
              >
                <rect x="26" y="18" width="106" height="126" rx="18" fill="#FAF7EE" stroke="#E2DCCB" strokeWidth="2" />
                <path d="M98 18V42C98 46.4183 101.582 50 106 50H132" fill="#E5DFCE" />
                <rect x="44" y="42" width="44" height="8" rx="4" fill="#31372B" fillOpacity="0.22" />
                <rect x="44" y="62" width="70" height="7" rx="3.5" fill="#D6CFBC" />
                <rect x="44" y="78" width="60" height="7" rx="3.5" fill="#D6CFBC" />
                <rect x="44" y="94" width="48" height="7" rx="3.5" fill="#D6CFBC" />
                <circle cx="122" cy="112" r="28" fill="#31372B" stroke="#FAF7EE" strokeWidth="3" />
                <path
                  d="M110 112.5L118.2 120.7L134.5 104"
                  stroke="#FAF7EE"
                  strokeWidth="4.5"
                  strokeLinecap="round"
                  strokeLinejoin="round"
                />
              </svg>
            </div>
          </div>
        </section>

        {/* 3 Metric Cards */}
        <section className="grid grid-cols-1 md:grid-cols-3 gap-5">
          <div className="rounded-2xl border border-[#E2DCCB] bg-[#FFFFFF] p-5 shadow-[0_8px_24px_-12px_rgba(49,55,43,0.1)] flex items-center justify-between">
            <div>
              <div className="text-xs font-semibold uppercase tracking-wider text-[#5E6556]">
                Total Requests
              </div>
              <div className="mt-2 text-3xl font-bold text-[#31372B]">
                {loading ? "—" : totalRequests}
              </div>
            </div>
            <div className="flex h-12 w-12 items-center justify-center rounded-2xl bg-[#FAF7EE] text-[#31372B] border border-[#E2DCCB]">
              <FileText className="h-6 w-6" />
            </div>
          </div>

          <div className="rounded-2xl border border-[#E2DCCB] bg-[#FFFFFF] p-5 shadow-[0_8px_24px_-12px_rgba(49,55,43,0.1)] flex items-center justify-between">
            <div>
              <div className="text-xs font-semibold uppercase tracking-wider text-[#5E6556]">
                Completed Briefs
              </div>
              <div className="mt-2 text-3xl font-bold text-[#31372B]">
                {loading ? "—" : completedBriefs}
              </div>
            </div>
            <div className="flex h-12 w-12 items-center justify-center rounded-2xl bg-[#31372B] text-[#FAF7EE] border border-[#31372B]">
              <CheckCircle2 className="h-6 w-6" />
            </div>
          </div>

          <div className="rounded-2xl border border-[#E2DCCB] bg-[#FFFFFF] p-5 shadow-[0_8px_24px_-12px_rgba(49,55,43,0.1)] flex items-center justify-between">
            <div>
              <div className="text-xs font-semibold uppercase tracking-wider text-[#5E6556]">
                Pending Reviews
              </div>
              <div className="mt-2 text-3xl font-bold text-[#31372B]">
                {loading ? "—" : pendingReviews}
              </div>
            </div>
            <div className="flex h-12 w-12 items-center justify-center rounded-2xl bg-[#F4EFE2] text-[#31372B] border border-[#E2DCCB]">
              <Clock className="h-6 w-6 text-[#31372B]" />
            </div>
          </div>
        </section>

        {/* Recent Requests */}
        <section className="rounded-3xl border border-[#E2DCCB] bg-[#FFFFFF] p-6 shadow-[0_10px_28px_-14px_rgba(49,55,43,0.1)] space-y-5">
          <div className="flex items-center justify-between gap-3">
            <div>
              <h2 className="text-lg font-bold text-[#31372B]">Recent Requests</h2>
              <p className="text-xs text-[#5E6556]">
                Select any project request to review requirements, clarifications, briefs, scopes, or proposals.
              </p>
            </div>
            <Link
              href="/projects"
              className="inline-flex items-center gap-1 text-sm font-semibold text-[#31372B] hover:opacity-75 transition shrink-0"
            >
              View All <ArrowRight className="h-4 w-4" />
            </Link>
          </div>

          {loading ? (
            <DashboardSkeleton />
          ) : recentRequests.length === 0 ? (
            <div className="rounded-2xl border border-dashed border-[#D6CFBC] bg-[#FAF7EE] p-10 text-center space-y-3">
              <div className="mx-auto flex h-12 w-12 items-center justify-center rounded-2xl bg-[#EFE9D8] text-[#31372B]">
                <FolderOpen className="h-6 w-6" />
              </div>
              <div className="space-y-1">
                <p className="text-base font-semibold text-[#31372B]">No project requests yet.</p>
                <p className="text-sm text-[#5E6556]">
                  Start by creating your first project brief.
                </p>
              </div>
              <div className="pt-1">
                <Link
                  href="/projects/new"
                  className="inline-flex items-center gap-2 rounded-xl bg-[#31372B] hover:bg-[#23281F] px-5 py-2.5 text-sm font-semibold text-[#FAF7EE] shadow-sm transition"
                >
                  <Plus className="h-4 w-4" /> Create New Request
                </Link>
              </div>
            </div>
          ) : (
            <div className="divide-y divide-[#E8E2D2]">
              {recentRequests.map((project) => {
                const displayDate = new Date(
                  project.updated_at || project.created_at
                ).toLocaleDateString(undefined, {
                  month: "short",
                  day: "numeric",
                  year: "numeric",
                });
                return (
                  <Link
                    key={project.id}
                    href={`/projects/${project.id}`}
                    className="group flex flex-col sm:flex-row sm:items-center justify-between gap-3 py-4 px-3 -mx-3 rounded-2xl hover:bg-[#FAF7EE] transition"
                  >
                    <div className="flex items-start gap-3.5 min-w-0">
                      <div className="flex h-10 w-10 shrink-0 items-center justify-center rounded-xl bg-[#FAF7EE] border border-[#E2DCCB] text-[#31372B] group-hover:bg-[#31372B] group-hover:text-[#FAF7EE] transition">
                        <FileText className="h-5 w-5" />
                      </div>
                      <div className="min-w-0 space-y-0.5">
                        <div className="text-sm font-semibold text-[#31372B] group-hover:underline transition truncate">
                          {project.title}
                        </div>
                        <p className="text-xs text-[#5E6556] line-clamp-1">
                          {project.raw_request}
                        </p>
                      </div>
                    </div>

                    <div className="flex flex-wrap sm:flex-nowrap items-center gap-3 sm:shrink-0 pl-13 sm:pl-0">
                      <ProjectStatusBadge status={project.status} />
                      <span className="inline-flex items-center gap-1.5 text-xs text-[#5E6556]">
                        <Calendar className="h-3.5 w-3.5 text-[#31372B]" />
                        {displayDate}
                      </span>
                      <ArrowRight className="h-4 w-4 text-[#5E6556] group-hover:text-[#31372B] transition hidden sm:block" />
                    </div>
                  </Link>
                );
              })}
            </div>
          )}
        </section>
      </div>
    </AppShell>
  );
}
