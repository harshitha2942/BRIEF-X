import React from "react";
import {
  AlertTriangle,
  CheckCircle2,
  Clock,
  FileWarning,
  HelpCircle,
  ShieldAlert,
  Sparkles,
} from "lucide-react";
import type {
  BriefApprovalStatus,
  HumanReviewStatus,
  ProjectStatus,
  QuestionPriority,
  QuestionStatus,
  RequirementStatus,
} from "@/types/briefready";

export const RequirementStatusBadge = React.memo(function RequirementStatusBadge({ status }: { status: RequirementStatus }) {
  const styles: Record<RequirementStatus, { cls: string; icon: React.ReactNode; label: string }> = {
    CONFIRMED: {
      cls: "bg-emerald-50 text-emerald-700 border-emerald-200",
      icon: <CheckCircle2 className="w-3.5 h-3.5" />,
      label: "Confirmed",
    },
    MISSING: {
      cls: "bg-amber-50 text-amber-700 border-amber-200",
      icon: <HelpCircle className="w-3.5 h-3.5" />,
      label: "Missing",
    },
    AMBIGUOUS: {
      cls: "bg-cyan-50 text-[#087E98] border-cyan-200",
      icon: <AlertTriangle className="w-3.5 h-3.5" />,
      label: "Unclear",
    },
    CONFLICTING: {
      cls: "bg-red-50 text-red-700 border-red-200",
      icon: <ShieldAlert className="w-3.5 h-3.5" />,
      label: "Conflicting",
    },
  };
  const s = styles[status];
  return (
    <span
      className={`inline-flex items-center gap-1.5 px-2.5 py-0.5 rounded-full text-xs font-semibold border ${s.cls}`}
    >
      {s.icon}
      {s.label}
    </span>
  );
});

export const PriorityBadge = React.memo(function PriorityBadge({ priority }: { priority: QuestionPriority }) {
  const styles: Record<QuestionPriority, string> = {
    CRITICAL: "bg-red-50 text-red-700 border-red-200",
    HIGH: "bg-amber-50 text-amber-700 border-amber-200",
    MEDIUM: "bg-cyan-50 text-[#087E98] border-cyan-200",
    LOW: "bg-slate-100 text-[#60738F] border-slate-200",
  };
  return (
    <span className={`inline-flex items-center px-2.5 py-0.5 rounded-md text-xs font-semibold border ${styles[priority]}`}>
      {priority}
    </span>
  );
});

export const QuestionStatusBadge = React.memo(function QuestionStatusBadge({ status }: { status: QuestionStatus }) {
  const styles: Record<QuestionStatus, string> = {
    OPEN: "bg-amber-50 text-amber-700 border-amber-200",
    ANSWERED: "bg-cyan-50 text-[#087E98] border-cyan-200",
    RESOLVED: "bg-emerald-50 text-emerald-700 border-emerald-200",
    SKIPPED: "bg-slate-100 text-[#60738F] border-slate-200",
  };
  return (
    <span className={`inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-semibold border ${styles[status]}`}>
      {status}
    </span>
  );
});

export const ReviewStatusBadge = React.memo(function ReviewStatusBadge({ status }: { status: HumanReviewStatus }) {
  const styles: Record<HumanReviewStatus, string> = {
    APPROVED: "bg-emerald-50 text-emerald-700 border-emerald-200",
    REJECTED: "bg-red-50 text-red-700 border-red-200",
    NEEDS_REVIEW: "bg-amber-50 text-amber-700 border-amber-200",
    PENDING: "bg-slate-100 text-[#60738F] border-slate-200",
  };
  return (
    <span className={`inline-flex items-center px-2 py-0.5 rounded-md text-[11px] font-medium border ${styles[status]}`}>
      Review: {status.replace("_", " ")}
    </span>
  );
});

export const ProjectStatusBadge = React.memo(function ProjectStatusBadge({ status }: { status: ProjectStatus }) {
  const map: Record<ProjectStatus, { cls: string; icon: React.ReactNode; label: string }> = {
    DRAFT: {
      cls: "bg-amber-50 text-amber-700 border-amber-200",
      icon: <Clock className="w-3 h-3" />,
      label: "Pending Review",
    },
    ANALYZED: {
      cls: "bg-purple-50 text-[#7138E8] border-purple-200",
      icon: <Sparkles className="w-3 h-3" />,
      label: "In Progress",
    },
    NEEDS_CLARIFICATION: {
      cls: "bg-orange-50 text-orange-700 border-orange-200",
      icon: <FileWarning className="w-3 h-3" />,
      label: "Additional Documents Required",
    },
    VALIDATED: {
      cls: "bg-emerald-50 text-[#10B981] border-emerald-200",
      icon: <CheckCircle2 className="w-3 h-3" />,
      label: "Completed",
    },
    BRIEF_APPROVED: {
      cls: "bg-emerald-50 text-[#10B981] border-emerald-200",
      icon: <CheckCircle2 className="w-3 h-3" />,
      label: "Completed",
    },
    ANALYSIS_FAILED: {
      cls: "bg-red-50 text-red-700 border-red-200",
      icon: <ShieldAlert className="w-3 h-3" />,
      label: "Failed",
    },
  };
  const cfg = map[status] || map.DRAFT;
  return (
    <span className={`inline-flex items-center gap-1.5 px-2.5 py-1 rounded-full text-xs font-semibold border ${cfg.cls}`}>
      {cfg.icon}
      {cfg.label}
    </span>
  );
});

export const BriefApprovalBadge = React.memo(function BriefApprovalBadge({ status }: { status: BriefApprovalStatus }) {
  const cls =
    status === "APPROVED"
      ? "bg-emerald-50 text-emerald-700 border-emerald-200"
      : status === "PENDING_APPROVAL"
        ? "bg-amber-50 text-amber-700 border-amber-200"
        : "bg-cyan-50 text-[#087E98] border-cyan-200";
  return (
    <span className={`inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-semibold border ${cls}`}>
      {status.replace("_", " ")}
    </span>
  );
});
