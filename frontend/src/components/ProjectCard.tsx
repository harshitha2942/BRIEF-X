import React from "react";
import Link from "next/link";
import { ArrowRight, MessageSquareMore, Trash2 } from "lucide-react";
import { api } from "@/lib/api";
import type { ProjectSummary } from "@/types/briefready";
import { CompletenessIndicator } from "@/components/CompletenessIndicator";
import { ProjectStatusBadge } from "@/components/StatusBadge";

interface ProjectCardProps {
  project: ProjectSummary;
  onDelete?: (project: ProjectSummary) => void;
}

export const ProjectCard = React.memo(function ProjectCard({ project, onDelete }: ProjectCardProps) {
  const counts = project.requirement_counts || {
    CONFIRMED: 0,
    MISSING: 0,
    AMBIGUOUS: 0,
    CONFLICTING: 0,
  };

  return (
    <div className="group rounded-2xl border border-[#DCEAF5] bg-white p-5 shadow-[0_8px_24px_-12px_rgba(16,36,73,0.12)] hover:border-[#06C8D8] transition flex flex-col justify-between gap-4">
      <div className="space-y-3">
        <div className="flex items-start justify-between gap-3">
          <div className="min-w-0">
            <Link
              href={`/projects/${project.id}`}
              onMouseEnter={() => api.prefetchForHref(`/projects/${project.id}`)}
              onFocus={() => api.prefetchForHref(`/projects/${project.id}`)}
              className="text-base font-semibold text-[#102449] hover:text-[#087E98] transition line-clamp-1"
            >
              {project.title}
            </Link>
            <p className="mt-1 text-xs text-[#60738F] line-clamp-2">{project.raw_request}</p>
          </div>
          <ProjectStatusBadge status={project.status} />
        </div>

        <CompletenessIndicator
          compact
          breakdown={{
            score: project.completeness_score,
            total_requirements:
              counts.CONFIRMED + counts.MISSING + counts.AMBIGUOUS + counts.CONFLICTING,
            confirmed_count: counts.CONFIRMED,
            missing_count: counts.MISSING,
            ambiguous_count: counts.AMBIGUOUS,
            conflicting_count: counts.CONFLICTING,
            needs_review_count: 0,
            open_questions_count: project.open_questions_count,
            answered_questions_count: 0,
            formula_description: "",
            penalties: {},
          }}
        />

        <div className="grid grid-cols-4 gap-1.5 text-center text-[11px]">
          <div className="rounded-lg bg-emerald-50 border border-emerald-100 py-1.5 text-emerald-700">
            <div className="font-bold">{counts.CONFIRMED}</div>
            <div className="text-[10px] text-[#60738F]">Confirmed</div>
          </div>
          <div className="rounded-lg bg-amber-50 border border-amber-100 py-1.5 text-amber-700">
            <div className="font-bold">{counts.MISSING}</div>
            <div className="text-[10px] text-[#60738F]">Missing</div>
          </div>
          <div className="rounded-lg bg-cyan-50 border border-cyan-100 py-1.5 text-[#087E98]">
            <div className="font-bold">{counts.AMBIGUOUS}</div>
            <div className="text-[10px] text-[#60738F]">Unclear</div>
          </div>
          <div className="rounded-lg bg-red-50 border border-red-100 py-1.5 text-red-700">
            <div className="font-bold">{counts.CONFLICTING}</div>
            <div className="text-[10px] text-[#60738F]">Conflicts</div>
          </div>
        </div>
      </div>

      <div className="flex items-center justify-between pt-3 border-t border-[#DCEAF5] text-xs">
        <div className="flex items-center gap-3 text-[#60738F]">
          <span className="inline-flex items-center gap-1">
            <MessageSquareMore className="w-3.5 h-3.5 text-amber-500" />
            {project.open_questions_count} open
          </span>
          {project.latest_brief_version ? (
            <span className="text-[#087E98] font-medium">Brief v{project.latest_brief_version}</span>
          ) : null}
        </div>
        <div className="flex items-center gap-2">
          {onDelete && (
            <button
              type="button"
              onClick={() => onDelete(project)}
              className="rounded-lg p-1.5 text-[#60738F] hover:bg-red-50 hover:text-red-600 transition"
              title="Delete request"
            >
              <Trash2 className="w-3.5 h-3.5" />
            </button>
          )}
          <Link
            href={`/projects/${project.id}`}
            onMouseEnter={() => api.prefetchForHref(`/projects/${project.id}`)}
            onFocus={() => api.prefetchForHref(`/projects/${project.id}`)}
            className="inline-flex items-center gap-1 font-semibold text-[#087E98] hover:text-[#06C8D8]"
          >
            Open <ArrowRight className="w-3.5 h-3.5" />
          </Link>
        </div>
      </div>
    </div>
  );
});
