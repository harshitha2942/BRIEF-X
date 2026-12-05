export type RequirementCategory =
  | "FUNCTIONAL"
  | "NON_FUNCTIONAL"
  | "ENTITY"
  | "CONSTRAINT"
  | "DELIVERABLE"
  | "USER_ROLE"
  | "DEPENDENCY"
  | "DEADLINE"
  | "ACCEPTANCE_CRITERIA";

export type RequirementStatus = "CONFIRMED" | "MISSING" | "AMBIGUOUS" | "CONFLICTING";
export type HumanReviewStatus = "PENDING" | "APPROVED" | "REJECTED" | "NEEDS_REVIEW";
export type QuestionPriority = "CRITICAL" | "HIGH" | "MEDIUM" | "LOW";
export type QuestionStatus = "OPEN" | "ANSWERED" | "SKIPPED" | "RESOLVED";
export type BriefApprovalStatus = "DRAFT" | "PENDING_APPROVAL" | "APPROVED";
export type ProjectStatus =
  | "DRAFT"
  | "ANALYZED"
  | "NEEDS_CLARIFICATION"
  | "VALIDATED"
  | "BRIEF_APPROVED"
  | "ANALYSIS_FAILED";

export interface User {
  id: string;
  email: string;
  full_name: string;
  created_at: string;
}

export interface AuthResponse {
  access_token: string;
  token_type: string;
  user: User;
}

export interface DocumentPreview {
  filename: string;
  file_type: "txt" | "pdf" | "docx";
  file_size_bytes: number;
  extracted_text: string;
}

export interface ProjectSummary {
  id: string;
  user_id: string;
  title: string;
  raw_request: string;
  normalized_request: string | null;
  status: ProjectStatus;
  completeness_score: number;
  completeness_breakdown: CompletenessBreakdown | Record<string, never>;
  last_error: string | null;
  created_at: string;
  updated_at: string;
  requirement_counts: Record<RequirementStatus, number>;
  open_questions_count: number;
  latest_brief_version: number | null;
}

export interface Requirement {
  id: string;
  project_id: string;
  code: string;
  title: string;
  description: string;
  category: RequirementCategory;
  status: RequirementStatus;
  human_review_status: HumanReviewStatus;
  confidence_score: number;
  source_evidence: string | null;
  source_span: { start: number; end: number } | null;
  classification_reason: string;
  suggested_clarification: string | null;
  is_inferred: boolean;
  needs_human_review: boolean;
  validation_flags: string[];
  depends_on: string[];
  conflict_with: string[];
  created_at: string;
  updated_at: string;
}

export interface Question {
  id: string;
  project_id: string;
  requirement_id: string | null;
  related_requirement_code: string | null;
  question_text: string;
  priority: QuestionPriority;
  impact_dimensions: string[];
  explanation: string;
  suggested_options: string[];
  user_answer: string | null;
  status: QuestionStatus;
  created_at: string;
  updated_at: string;
}

export interface CompletenessBreakdown {
  score: number;
  total_requirements: number;
  confirmed_count: number;
  missing_count: number;
  ambiguous_count: number;
  conflicting_count: number;
  needs_review_count: number;
  open_questions_count: number;
  answered_questions_count: number;
  formula_description: string;
  penalties: Record<string, number>;
}

export interface ValidationFinding {
  severity: "INFO" | "WARNING" | "ERROR";
  rule: string;
  message: string;
  requirement_id: string | null;
  requirement_code: string | null;
}

export interface ValidationResult {
  project_id: string;
  passed: boolean;
  findings: ValidationFinding[];
  updated_requirements_count: number;
  completeness: CompletenessBreakdown;
  validated_at: string;
}

export interface AnalysisData {
  project: ProjectSummary;
  requirements: Requirement[];
  questions: Question[];
  validation: ValidationResult;
}

export interface BriefContent {
  project_overview: string;
  project_objectives: string[];
  confirmed_scope: string[];
  functional_requirements: string[];
  non_functional_requirements: string[];
  user_roles: string[];
  deliverables: string[];
  constraints: string[];
  dependencies: string[];
  unresolved_questions: string[];
  assumptions_requiring_approval: string[];
  acceptance_criteria: string[];
  approval_status: BriefApprovalStatus;
}

export interface BriefVersion {
  id: string;
  project_id: string;
  version_number: number;
  approval_status: BriefApprovalStatus;
  content: BriefContent;
  created_by: string;
  decision_note: string | null;
  created_at: string;
}

export interface Decision {
  id: string;
  project_id: string;
  requirement_id: string | null;
  user_id: string;
  action: string;
  previous_value: string | null;
  new_value: string | null;
  note: string | null;
  created_at: string;
}

export interface AuditLog {
  id: string;
  project_id: string | null;
  user_id: string;
  event_type: string;
  summary: string;
  metadata: Record<string, unknown>;
  created_at: string;
}

export interface ProjectHistory {
  project_id: string;
  brief_versions: BriefVersion[];
  decisions: Decision[];
  audit_logs: AuditLog[];
}

export interface HealthInfo {
  status: string;
  service: string;
  environment: string;
  storage_backend: string;
  llm_provider: string;
  llm_configured: boolean;
}

export type ScopeApprovalStatus = "DRAFT" | "APPROVED";

export interface AdditionalRequirementSuggestion {
  title: string;
  description: string;
  impact_note: string;
  requires_separate_approval: boolean;
  ai_suggested: boolean;
}

export interface ScopeContent {
  scope_summary: string;
  included_features: string[];
  included_functionalities: string[];
  agreed_deliverables: string[];
  explicitly_excluded: string[];
  not_in_approved_scope: string[];
  additional_requirements: AdditionalRequirementSuggestion[];
  unresolved_warnings: string[];
}

export interface ScopeVersion {
  id: string;
  project_id: string;
  version_number: number;
  approval_status: ScopeApprovalStatus;
  content: ScopeContent;
  decision_note: string | null;
  approved_at: string | null;
  created_at: string;
}

export type ProposalApprovalStatus = "DRAFT" | "APPROVED";

export interface ProposalApprovalSection {
  approval_status: ProposalApprovalStatus;
  scope_approval_status: string;
  client_signoff_label: string;
  provider_signoff_label: string;
  approved_at: string | null;
  notes: string | null;
}

export interface ProposalContent {
  proposal_title: string;
  client_name: string;
  project_name: string;
  project_overview: string;
  project_objectives: string[];
  approved_project_scope: string[];
  included_features: string[];
  excluded_features: string[];
  optional_features: string[];
  deliverables: string[];
  client_responsibilities: string[];
  developer_responsibilities: string[];
  timeline_and_milestones: string[];
  estimated_cost: string;
  terms_and_conditions: string[];
  approval_section: ProposalApprovalSection;
}

export interface ProposalVersion {
  id: string;
  project_id: string;
  scope_version_id: string | null;
  version_number: number;
  approval_status: ProposalApprovalStatus;
  content: ProposalContent;
  decision_note: string | null;
  approved_at: string | null;
  created_at: string;
}
