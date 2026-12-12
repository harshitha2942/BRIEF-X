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
import { useAuth } from "@/lib/auth-context";
import type { ProjectSummary } from "@/types/briefready";

export default function DashboardPage() {
  const { user } = useAuth();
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

        {/* Hero Banner */}
        <section className="relative overflow-hidden rounded-3xl border border-[#DCEAF5] bg-gradient-to-br from-white via-[#EAF6FF] to-[#D4F7FC] p-6 sm:p-10 shadow-[0_14px_34px_-16px_rgba(16,36,73,0.16)]">
          {/* Subtle abstract curved shapes */}
          <svg
            aria-hidden="true"
            viewBox="0 0 600 300"
            className="pointer-events-none absolute -right-12 -top-10 h-72 w-auto opacity-65"
            fill="none"
          >
            <circle cx="430" cy="110" r="145" fill="#06C8D8" fillOpacity="0.10" />
            <circle cx="490" cy="210" r="110" fill="#22D3EE" fillOpacity="0.14" />
            <path
              d="M250 280C320 200 410 210 560 95"
              stroke="#06C8D8"
              strokeOpacity="0.22"
              strokeWidth="2"
            />
          </svg>

          <div className="relative z-10 flex flex-col lg:flex-row lg:items-center justify-between gap-8">
            <div className="max-w-2xl space-y-4">
              <div className="flex flex-wrap items-center gap-2">
                <span className="inline-flex items-center gap-2 rounded-full border border-[#BDEFF5] bg-white/90 px-3.5 py-1 text-xs font-semibold text-[#087E98] shadow-2xs">
                  <Sparkles className="h-3.5 w-3.5 text-[#06C8D8]" />
                  AI-Powered Project Brief Generator
                </span>
                {user?.is_demo && (
                  <span className="inline-flex items-center gap-1.5 rounded-full border border-amber-200 bg-amber-50/95 px-3 py-1 text-xs font-semibold text-amber-800 shadow-2xs">
                    Demo Account
                  </span>
                )}
              </div>

              <h1 className="text-3xl sm:text-4xl font-bold tracking-tight text-[#102449]">
                Welcome to BriefReady!
              </h1>

              <p className="text-sm sm:text-base text-[#60738F] leading-relaxed max-w-xl">
                Turn vague ideas into clear, complete and actionable project briefs.
              </p>

              <div className="pt-1">
                <Link
                  href="/projects/new"
                  className="inline-flex items-center gap-2 rounded-2xl bg-gradient-to-r from-[#06C8D8] to-[#087E98] px-5 py-3 text-sm font-semibold text-white shadow-md hover:opacity-95 transition"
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
                <rect x="26" y="18" width="106" height="126" rx="18" fill="#FFFFFF" stroke="#DCEAF5" strokeWidth="2" />
                <path d="M98 18V42C98 46.4183 101.582 50 106 50H132" fill="#E3F8FC" />
                <rect x="44" y="42" width="44" height="8" rx="4" fill="#CBE7F7" />
                <rect x="44" y="62" width="70" height="7" rx="3.5" fill="#DCEAF5" />
                <rect x="44" y="78" width="60" height="7" rx="3.5" fill="#DCEAF5" />
                <rect x="44" y="94" width="48" height="7" rx="3.5" fill="#DCEAF5" />
                <circle cx="122" cy="112" r="28" fill="url(#hero-doc-grad)" />
                <path
                  d="M110 112.5L118.2 120.7L134.5 104"
                  stroke="#FFFFFF"
                  strokeWidth="4.5"
                  strokeLinecap="round"
                  strokeLinejoin="round"
                />
                <defs>
                  <linearGradient id="hero-doc-grad" x1="94" y1="84" x2="150" y2="140" gradientUnits="userSpaceOnUse">
                    <stop offset="0%" stopColor="#06C8D8" />
                    <stop offset="100%" stopColor="#087E98" />
                  </linearGradient>
                </defs>
              </svg>
            </div>
          </div>
        </section>

        {/* 3 Metric Cards */}
        <section className="grid grid-cols-1 md:grid-cols-3 gap-5">
          <div className="rounded-2xl border border-[#DCEAF5] bg-gradient-to-br from-white to-[#F4FBFF] p-5 shadow-[0_8px_24px_-12px_rgba(16,36,73,0.12)] flex items-center justify-between">
            <div>
              <div className="text-xs font-semibold uppercase tracking-wider text-[#60738F]">
                Total Requests
              </div>
              <div className="mt-2 text-3xl font-bold text-[#102449]">
                {loading ? "—" : totalRequests}
              </div>
            </div>
            <div className="flex h-12 w-12 items-center justify-center rounded-2xl bg-[#E6FAFC] text-[#06C8D8] border border-[#BDEFF5]">
              <FileText className="h-6 w-6" />
            </div>
          </div>

          <div className="rounded-2xl border border-[#DCEAF5] bg-gradient-to-br from-white to-[#F7F3FF] p-5 shadow-[0_8px_24px_-12px_rgba(16,36,73,0.12)] flex items-center justify-between">
            <div>
              <div className="text-xs font-semibold uppercase tracking-wider text-[#60738F]">
                Completed Briefs
              </div>
              <div className="mt-2 text-3xl font-bold text-[#102449]">
                {loading ? "—" : completedBriefs}
              </div>
            </div>
            <div className="flex h-12 w-12 items-center justify-center rounded-2xl bg-[#F2ECFE] text-[#7138E8] border border-[#DFD0FC]">
              <CheckCircle2 className="h-6 w-6" />
            </div>
          </div>

          <div className="rounded-2xl border border-[#DCEAF5] bg-gradient-to-br from-white to-[#EFFBFD] p-5 shadow-[0_8px_24px_-12px_rgba(16,36,73,0.12)] flex items-center justify-between">
            <div>
              <div className="text-xs font-semibold uppercase tracking-wider text-[#60738F]">
                Pending Reviews
              </div>
              <div className="mt-2 text-3xl font-bold text-[#102449]">
                {loading ? "—" : pendingReviews}
              </div>
            </div>
            <div className="flex h-12 w-12 items-center justify-center rounded-2xl bg-cyan-50 text-[#22D3EE] border border-cyan-200">
              <Clock className="h-6 w-6 text-[#087E98]" />
            </div>
          </div>
        </section>

        {/* Recent Requests */}
        <section className="rounded-3xl border border-[#DCEAF5] bg-white p-6 shadow-[0_10px_28px_-14px_rgba(16,36,73,0.12)] space-y-5">
          <div className="flex items-center justify-between gap-3">
            <div>
              <h2 className="text-lg font-bold text-[#102449]">Recent Requests</h2>
              <p className="text-xs text-[#60738F]">
                Select any project request to review requirements, clarifications, briefs, scopes, or proposals.
              </p>
            </div>
            <Link
              href="/projects"
              className="inline-flex items-center gap-1 text-sm font-semibold text-[#087E98] hover:text-[#06C8D8] transition shrink-0"
            >
              View All <ArrowRight className="h-4 w-4" />
            </Link>
          </div>

          {loading ? (
            <DashboardSkeleton />
          ) : recentRequests.length === 0 ? (
            <div className="rounded-2xl border border-dashed border-[#DCEAF5] bg-[#F8FBFF] p-10 text-center space-y-3">
              <div className="mx-auto flex h-12 w-12 items-center justify-center rounded-2xl bg-[#E6FAFC] text-[#087E98]">
                <FolderOpen className="h-6 w-6" />
              </div>
              <div className="space-y-1">
                <p className="text-base font-semibold text-[#102449]">No project requests yet.</p>
                <p className="text-sm text-[#60738F]">
                  Start by creating your first project brief.
                </p>
              </div>
              <div className="pt-1">
                <Link
                  href="/projects/new"
                  className="inline-flex items-center gap-2 rounded-xl bg-gradient-to-r from-[#06C8D8] to-[#087E98] px-5 py-2.5 text-sm font-semibold text-white shadow-sm hover:opacity-95 transition"
                >
                  <Plus className="h-4 w-4" /> Create New Request
                </Link>
              </div>
            </div>
          ) : (
            <div className="divide-y divide-[#DCEAF5]">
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
                    className="group flex flex-col sm:flex-row sm:items-center justify-between gap-3 py-4 px-3 -mx-3 rounded-2xl hover:bg-[#F1F7FF]/80 transition"
                  >
                    <div className="flex items-start gap-3.5 min-w-0">
                      <div className="flex h-10 w-10 shrink-0 items-center justify-center rounded-xl bg-[#E6FAFC] border border-[#BDEFF5] text-[#087E98] group-hover:bg-[#06C8D8] group-hover:text-white transition">
                        <FileText className="h-5 w-5" />
                      </div>
                      <div className="min-w-0 space-y-0.5">
                        <div className="text-sm font-semibold text-[#102449] group-hover:text-[#087E98] transition truncate">
                          {project.title}
                        </div>
                        <p className="text-xs text-[#60738F] line-clamp-1">
                          {project.raw_request}
                        </p>
                      </div>
                    </div>

                    <div className="flex flex-wrap sm:flex-nowrap items-center gap-3 sm:shrink-0 pl-13 sm:pl-0">
                      <ProjectStatusBadge status={project.status} />
                      <span className="inline-flex items-center gap-1.5 text-xs text-[#60738F]">
                        <Calendar className="h-3.5 w-3.5 text-[#087E98]" />
                        {displayDate}
                      </span>
                      <ArrowRight className="h-4 w-4 text-[#60738F] group-hover:text-[#087E98] transition hidden sm:block" />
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
