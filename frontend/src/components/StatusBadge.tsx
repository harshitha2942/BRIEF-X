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
      cls: "bg-[#EAEBE0] text-[#28301F] border-[#C1C6B0]",
      icon: <CheckCircle2 className="w-3.5 h-3.5" />,
      label: "Confirmed",
    },
    MISSING: {
      cls: "bg-[#F4EFE0] text-[#5C4E32] border-[#DCD0B2]",
      icon: <HelpCircle className="w-3.5 h-3.5" />,
      label: "Missing",
    },
    AMBIGUOUS: {
      cls: "bg-[#ECE9DF] text-[#454C3D] border-[#CEC9B6]",
      icon: <AlertTriangle className="w-3.5 h-3.5" />,
      label: "Unclear",
    },
    CONFLICTING: {
      cls: "bg-[#F3EAE6] text-[#693A32] border-[#DEC3BA]",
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
    CRITICAL: "bg-[#F3EAE6] text-[#693A32] border-[#DEC3BA]",
    HIGH: "bg-[#F4EFE0] text-[#5C4E32] border-[#DCD0B2]",
    MEDIUM: "bg-[#ECE9DF] text-[#31372B] border-[#CEC9B6]",
    LOW: "bg-[#F4F1E8] text-[#5E6556] border-[#E2DCCB]",
  };
  return (
    <span className={`inline-flex items-center px-2.5 py-0.5 rounded-md text-xs font-semibold border ${styles[priority]}`}>
      {priority}
    </span>
  );
});

export const QuestionStatusBadge = React.memo(function QuestionStatusBadge({ status }: { status: QuestionStatus }) {
  const styles: Record<QuestionStatus, string> = {
    OPEN: "bg-[#F4EFE0] text-[#5C4E32] border-[#DCD0B2]",
    ANSWERED: "bg-[#ECE9DF] text-[#31372B] border-[#CEC9B6]",
    RESOLVED: "bg-[#EAEBE0] text-[#28301F] border-[#C1C6B0]",
    SKIPPED: "bg-[#F4F1E8] text-[#5E6556] border-[#E2DCCB]",
  };
  return (
    <span className={`inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-semibold border ${styles[status]}`}>
      {status}
    </span>
  );
});

export const ReviewStatusBadge = React.memo(function ReviewStatusBadge({ status }: { status: HumanReviewStatus }) {
  const styles: Record<HumanReviewStatus, string> = {
    APPROVED: "bg-[#EAEBE0] text-[#28301F] border-[#C1C6B0]",
    REJECTED: "bg-[#F3EAE6] text-[#693A32] border-[#DEC3BA]",
    NEEDS_REVIEW: "bg-[#F4EFE0] text-[#5C4E32] border-[#DCD0B2]",
    PENDING: "bg-[#F4F1E8] text-[#5E6556] border-[#E2DCCB]",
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
      cls: "bg-[#F4EFE0] text-[#5C4E32] border-[#DCD0B2]",
      icon: <Clock className="w-3 h-3" />,
      label: "Pending Review",
    },
    ANALYZED: {
      cls: "bg-[#ECE9DF] text-[#31372B] border-[#CEC9B6]",
      icon: <Sparkles className="w-3 h-3" />,
      label: "In Progress",
    },
    NEEDS_CLARIFICATION: {
      cls: "bg-[#F4ECE0] text-[#61492C] border-[#DDD0B6]",
      icon: <FileWarning className="w-3 h-3" />,
      label: "Additional Documents Required",
    },
    VALIDATED: {
      cls: "bg-[#EAEBE0] text-[#28301F] border-[#C1C6B0]",
      icon: <CheckCircle2 className="w-3 h-3" />,
      label: "Completed",
    },
    BRIEF_APPROVED: {
      cls: "bg-[#31372B] text-[#FAF7EE] border-[#31372B]",
      icon: <CheckCircle2 className="w-3 h-3" />,
      label: "Completed",
    },
    ANALYSIS_FAILED: {
      cls: "bg-[#F3EAE6] text-[#693A32] border-[#DEC3BA]",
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
      ? "bg-[#31372B] text-[#FAF7EE] border-[#31372B]"
      : status === "PENDING_APPROVAL"
        ? "bg-[#F4EFE0] text-[#5C4E32] border-[#DCD0B2]"
        : "bg-[#ECE9DF] text-[#31372B] border-[#CEC9B6]";
  return (
    <span className={`inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-semibold border ${cls}`}>
      {status.replace("_", " ")}
    </span>
  );
});
