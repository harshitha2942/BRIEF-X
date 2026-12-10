"use client";

import React, { useCallback, useEffect, useMemo, useState } from "react";
import dynamic from "next/dynamic";
import Link from "next/link";
import { FolderOpen, Plus, Search } from "lucide-react";
import { AppShell } from "@/components/AppShell";
import { ErrorBanner } from "@/components/FeedbackBanner";
import { ProjectCard } from "@/components/ProjectCard";
import { ProjectGridSkeleton } from "@/components/Skeletons";

const ConfirmDialog = dynamic(
  () => import("@/components/ConfirmDialog").then((m) => m.ConfirmDialog),
  { ssr: false }
);
import { api } from "@/lib/api";
import type { ProjectStatus, ProjectSummary } from "@/types/briefready";

const STATUS_FILTERS: Array<{ key: "ALL" | ProjectStatus; label: string }> = [
  { key: "ALL", label: "All Requests" },
  { key: "BRIEF_APPROVED", label: "Completed" },
  { key: "ANALYZED", label: "In Progress" },
  { key: "NEEDS_CLARIFICATION", label: "Additional Docs Required" },
  { key: "DRAFT", label: "Pending Review" },
  { key: "ANALYSIS_FAILED", label: "Failed" },
];

export default function MyRequestsPage() {
  const [projects, setProjects] = useState<ProjectSummary[]>([]);
  const [search, setSearch] = useState("");
  const [statusFilter, setStatusFilter] = useState<"ALL" | ProjectStatus>("ALL");
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [deleteTarget, setDeleteTarget] = useState<ProjectSummary | null>(null);
  const [deleting, setDeleting] = useState(false);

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

  const filtered = useMemo(() => {
    return projects.filter((p) => {
      if (statusFilter !== "ALL") {
        if (statusFilter === "BRIEF_APPROVED") {
          if (p.status !== "BRIEF_APPROVED" && p.status !== "VALIDATED") return false;
        } else if (p.status !== statusFilter) {
          return false;
        }
      }
      if (search.trim()) {
        const q = search.trim().toLowerCase();
        return (
          p.title.toLowerCase().includes(q) ||
          p.raw_request.toLowerCase().includes(q)
        );
      }
      return true;
    });
  }, [projects, search, statusFilter]);

  const handleRequestDelete = useCallback((target: ProjectSummary) => {
    setDeleteTarget(target);
  }, []);

  const handleConfirmDelete = async () => {
    if (!deleteTarget) return;
    setDeleting(true);
    try {
      await api.deleteProject(deleteTarget.id);
      setProjects((prev) => prev.filter((p) => p.id !== deleteTarget.id));
      setDeleteTarget(null);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to delete request.");
    } finally {
      setDeleting(false);
    }
  };

  return (
    <AppShell>
      <div className="space-y-6">
        <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
          <div>
            <h1 className="text-2xl font-bold text-[#31372B]">My Requests</h1>
            <p className="text-sm text-[#5E6556]">
              All project requests, requirement analyses, scopes, briefs, and proposals in your workspace.
            </p>
          </div>
          <Link
            href="/projects/new"
            className="inline-flex items-center justify-center gap-2 rounded-xl bg-[#31372B] hover:bg-[#23281F] px-4 py-2.5 text-sm font-semibold text-[#FAF7EE] shadow-sm transition"
          >
            <Plus className="h-4 w-4" /> Create New Request
          </Link>
        </div>

        <ErrorBanner message={error} onDismiss={() => setError(null)} />

        <div className="flex flex-col lg:flex-row lg:items-center justify-between gap-3">
          <div className="flex flex-wrap gap-2">
            {STATUS_FILTERS.map((tab) => (
              <button
                key={tab.key}
                type="button"
                onClick={() => setStatusFilter(tab.key)}
                className={`rounded-xl px-3.5 py-1.5 text-xs font-semibold border transition ${
                  statusFilter === tab.key
                    ? "border-[#31372B] bg-[#31372B] text-[#FAF7EE]"
                    : "border-[#E2DCCB] bg-[#FFFFFF] text-[#5E6556] hover:border-[#31372B] hover:text-[#31372B]"
                }`}
              >
                {tab.label}
              </button>
            ))}
          </div>

          <div className="relative w-full lg:w-72">
            <Search className="w-4 h-4 text-[#5E6556] absolute left-3 top-1/2 -translate-y-1/2" />
            <input
              value={search}
              onChange={(e) => setSearch(e.target.value)}
              placeholder="Search requests..."
              className="w-full rounded-xl border border-[#D6CFBC] bg-[#FFFFFF] pl-9 pr-3 py-2 text-xs text-[#31372B] placeholder-[#5E6556]/70 focus:border-[#31372B] focus:outline-none"
            />
          </div>
        </div>

        {loading ? (
          <ProjectGridSkeleton />
        ) : filtered.length === 0 ? (
          <div className="rounded-2xl border border-dashed border-[#D6CFBC] bg-[#FFFFFF] p-10 text-center space-y-3">
            <div className="mx-auto flex h-12 w-12 items-center justify-center rounded-2xl bg-[#F4EFE2] text-[#31372B]">
              <FolderOpen className="h-6 w-6" />
            </div>
            <p className="text-base font-semibold text-[#31372B]">
              {projects.length === 0 ? "No project requests yet." : "No matching requests found."}
            </p>
            <p className="text-sm text-[#5E6556]">
              {projects.length === 0
                ? "Start by creating your first project brief."
                : "Try adjusting your status filter or search query."}
            </p>
            {projects.length === 0 && (
              <Link
                href="/projects/new"
                className="inline-flex items-center gap-2 rounded-xl bg-[#31372B] hover:bg-[#23281F] px-5 py-2.5 text-sm font-semibold text-[#FAF7EE] transition"
              >
                <Plus className="h-4 w-4" /> Create New Request
              </Link>
            )}
          </div>
        ) : (
          <div className="grid grid-cols-1 md:grid-cols-2 xl:grid-cols-3 gap-5">
            {filtered.map((proj) => (
              <ProjectCard
                key={proj.id}
                project={proj}
                onDelete={handleRequestDelete}
              />
            ))}
          </div>
        )}
      </div>

      <ConfirmDialog
        open={deleteTarget !== null}
        title="Delete Request?"
        description={`Are you sure you want to permanently delete "${deleteTarget?.title}" and all its requirements, clarifications, briefs, scopes, and proposals?`}
        confirmLabel="Delete Request"
        danger
        loading={deleting}
        onConfirm={handleConfirmDelete}
        onCancel={() => setDeleteTarget(null)}
      />
    </AppShell>
  );
}
