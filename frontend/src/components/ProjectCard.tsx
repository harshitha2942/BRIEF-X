import React from "react";
import Link from "next/link";
import { ArrowRight, MessageSquareMore, Trash2 } from "lucide-react";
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
    <div className="group rounded-2xl border border-[#E2DCCB] bg-[#FFFFFF] p-5 shadow-[0_8px_24px_-12px_rgba(49,55,43,0.1)] hover:border-[#31372B] transition flex flex-col justify-between gap-4">
      <div className="space-y-3">
        <div className="flex items-start justify-between gap-3">
          <div className="min-w-0">
            <Link
              href={`/projects/${project.id}`}
              className="text-base font-semibold text-[#31372B] hover:underline transition line-clamp-1"
            >
              {project.title}
            </Link>
            <p className="mt-1 text-xs text-[#5E6556] line-clamp-2">{project.raw_request}</p>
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
          <div className="rounded-lg bg-[#EAEBE0] border border-[#C1C6B0] py-1.5 text-[#28301F]">
            <div className="font-bold">{counts.CONFIRMED}</div>
            <div className="text-[10px] text-[#5E6556]">Confirmed</div>
          </div>
          <div className="rounded-lg bg-[#F4EFE0] border border-[#DCD0B2] py-1.5 text-[#5C4E32]">
            <div className="font-bold">{counts.MISSING}</div>
            <div className="text-[10px] text-[#5E6556]">Missing</div>
          </div>
          <div className="rounded-lg bg-[#ECE9DF] border border-[#CEC9B6] py-1.5 text-[#31372B]">
            <div className="font-bold">{counts.AMBIGUOUS}</div>
            <div className="text-[10px] text-[#5E6556]">Unclear</div>
          </div>
          <div className="rounded-lg bg-[#F3EAE6] border border-[#DEC3BA] py-1.5 text-[#693A32]">
            <div className="font-bold">{counts.CONFLICTING}</div>
            <div className="text-[10px] text-[#5E6556]">Conflicts</div>
          </div>
        </div>
      </div>

      <div className="flex items-center justify-between pt-3 border-t border-[#E2DCCB] text-xs">
        <div className="flex items-center gap-3 text-[#5E6556]">
          <span className="inline-flex items-center gap-1">
            <MessageSquareMore className="w-3.5 h-3.5 text-[#5C4E32]" />
            {project.open_questions_count} open
          </span>
          {project.latest_brief_version ? (
            <span className="text-[#31372B] font-medium">Brief v{project.latest_brief_version}</span>
          ) : null}
        </div>
        <div className="flex items-center gap-2">
          {onDelete && (
            <button
              type="button"
              onClick={() => onDelete(project)}
              className="rounded-lg p-1.5 text-[#5E6556] hover:bg-[#F3EAE6] hover:text-[#693A32] transition"
              title="Delete request"
            >
              <Trash2 className="w-3.5 h-3.5" />
            </button>
          )}
          <Link
            href={`/projects/${project.id}`}
            className="inline-flex items-center gap-1 font-semibold text-[#31372B] hover:opacity-75"
          >
            Open <ArrowRight className="w-3.5 h-3.5" />
          </Link>
        </div>
      </div>
    </div>
  );
});
