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
  is_demo?: boolean;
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
  detected_language?: string;
  language_confidence?: number;
  preferred_client_language?: string;
  language_metadata?: Record<string, unknown>;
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
  original_text?: string | null;
  original_language?: string;
  language_confidence?: number;
  english_interpretation?: string | null;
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
  preferred_language?: string;
  question_text_en?: string | null;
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

// --- Round 3 Types ---
export interface ShareLink {
  id: string;
  project_id: string;
  token_prefix: string;
  client_name: string;
  client_email: string | null;
  client_phone: string | null;
  preferred_language: string;
  expires_at: string;
  revoked_at: string | null;
  last_accessed_at: string | null;
  access_count: number;
  is_active: boolean;
  created_at: string;
}

export interface ShareLinkCreated extends ShareLink {
  share_token: string;
  portal_url: string;
}

export interface ClientResponseItem {
  id: string;
  project_id: string;
  share_link_id: string | null;
  question_id: string | null;
  requirement_id: string | null;
  client_name: string;
  response_text: string;
  response_language: string;
  additional_notes: string | null;
  revalidation_summary: Record<string, unknown>;
  review_status: "PENDING_OWNER_REVIEW" | "ACCEPTED" | "REJECTED";
  created_at: string;
}

export interface ClientApprovalItem {
  id: string;
  project_id: string;
  share_link_id: string | null;
  artifact_type: "SCOPE" | "PROPOSAL";
  artifact_version_id: string | null;
  version_number: number | null;
  decision: "APPROVED" | "REJECTED";
  client_name: string;
  comment: string | null;
  created_at: string;
}

export interface ClientActivityData {
  share_links: ShareLink[];
  responses: ClientResponseItem[];
  approvals: ClientApprovalItem[];
}

export interface PortalRequirementPublic {
  id: string;
  code: string;
  title: string;
  description: string;
  category: RequirementCategory;
  status: RequirementStatus;
  human_review_status: HumanReviewStatus;
  confidence_score: number;
  source_evidence: string | null;
  original_text?: string | null;
  original_language: string;
  language_confidence: number;
  english_interpretation?: string | null;
  suggested_clarification?: string | null;
  needs_human_review: boolean;
}

export interface PortalQuestionPublic {
  id: string;
  requirement_id: string | null;
  related_requirement_code: string | null;
  question_text: string;
  question_text_en?: string | null;
  preferred_language: string;
  priority: QuestionPriority;
  explanation: string;
  suggested_options: string[];
  user_answer: string | null;
  status: QuestionStatus;
}

export interface PublicPortalView {
  project_id: string;
  title: string;
  status: ProjectStatus;
  project_summary: string;
  detected_language: string;
  language_confidence: number;
  preferred_client_language: string;
  client_name: string;
  expires_at: string;
  completeness: CompletenessBreakdown;
  confirmed_requirements: PortalRequirementPublic[];
  attention_requirements: PortalRequirementPublic[];
  questions: PortalQuestionPublic[];
  latest_scope: ScopeVersion | null;
  latest_proposal: ProposalVersion | null;
  recent_responses: ClientResponseItem[];
  recent_approvals: ClientApprovalItem[];
}

export interface PortalSubmitResult {
  message: string;
  updated_requirements_count: number;
  reanalysed_requirements_count: number;
  completeness: CompletenessBreakdown;
  scope_impact_notes: string[];
  proposal_impact_notes: string[];
  requires_owner_review: boolean;
  portal: PublicPortalView;
}

export interface RequirementVersionItem {
  id: string;
  project_id: string;
  version_number: number;
  trigger_event: string;
  requirements_count: number;
  requirements_snapshot: Array<Record<string, unknown>>;
  created_at: string;
}

export interface RequirementDiffItem {
  code: string;
  change_type: "ADDED" | "REMOVED" | "MODIFIED" | "UNCHANGED";
  title: string;
  previous: Record<string, unknown> | null;
  current: Record<string, unknown> | null;
  changed_fields: string[];
  resolved_ambiguity: boolean;
  newly_introduced_conflict: boolean;
  source_evidence: string | null;
  source_span: { start: number; end: number } | null;
}

export interface SectionDiffItem {
  section: string;
  change_type: "ADDED" | "REMOVED" | "MODIFIED" | "UNCHANGED";
  before_items: string[];
  after_items: string[];
  added_items: string[];
  removed_items: string[];
}

export interface VersionCompareData {
  project_id: string;
  requirement_versions: RequirementVersionItem[];
  from_req_version: number | null;
  to_req_version: number | null;
  added_requirements: RequirementDiffItem[];
  removed_requirements: RequirementDiffItem[];
  modified_requirements: RequirementDiffItem[];
  unchanged_requirements: RequirementDiffItem[];
  resolved_ambiguities: RequirementDiffItem[];
  newly_introduced_conflicts: RequirementDiffItem[];
  brief_comparison: SectionDiffItem[];
  scope_comparison: SectionDiffItem[];
  proposal_comparison: SectionDiffItem[];
}

export interface ReviewerCommentItem {
  id: string;
  project_id: string;
  requirement_id: string | null;
  author_name: string;
  comment_text: string;
  source_quote: string | null;
  status: "OPEN" | "RESOLVED";
  resolved_at: string | null;
  created_at: string;
}

export interface ChangeImpactItem {
  code: string;
  title: string;
  change_type: string;
  original_summary: string | null;
  updated_summary: string | null;
  affected_dependencies: string[];
  affected_brief_sections: string[];
  affected_scope_areas: string[];
  affected_proposal_sections: string[];
  workload_impact: string;
}

export interface ChangeImpactSummary {
  overview: string;
  added_count: number;
  modified_count: number;
  removed_count: number;
  dependency_ripple_count: number;
  affected_brief_sections: string[];
  affected_scope_areas: string[];
  affected_proposal_sections: string[];
  workload_estimate_note: string;
  client_approval_required: boolean;
  human_review_required: boolean;
  items: ChangeImpactItem[];
}

export interface ChangeImpactRecord {
  id: string;
  project_id: string;
  from_version: number | null;
  to_version: number | null;
  baseline_request_text: string;
  updated_request_text: string;
  summary: ChangeImpactSummary;
  created_at: string;
}

export interface NotificationPreference {
  project_id: string;
  client_email: string | null;
  client_whatsapp: string | null;
  email_enabled: boolean;
  whatsapp_enabled: boolean;
  whatsapp_consent: boolean;
  reminder_hours: number;
  last_reminded_at: string | null;
  email_provider_configured: boolean;
  whatsapp_provider_configured: boolean;
}

export interface CommunicationLogItem {
  id: string;
  project_id: string;
  channel: string;
  event_type: string;
  recipient: string;
  subject: string | null;
  message_body: string;
  portal_url: string | null;
  status: string;
  provider_message_id: string | null;
  retry_count: number;
  error_message: string | null;
  created_at: string;
}

export interface NotificationDispatchSummary {
  email_provider_configured: boolean;
  whatsapp_provider_configured: boolean;
  logs: CommunicationLogItem[];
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

// --- Round 3 Types ---
export interface ShareLink {
  id: string;
  project_id: string;
  token_prefix: string;
  client_name: string;
  client_email: string | null;
  client_phone: string | null;
  preferred_language: string;
  expires_at: string;
  revoked_at: string | null;
  last_accessed_at: string | null;
  access_count: number;
  is_active: boolean;
  created_at: string;
}

export interface ShareLinkCreated extends ShareLink {
  share_token: string;
  portal_url: string;
}

export interface ClientResponseItem {
  id: string;
  project_id: string;
  share_link_id: string | null;
  question_id: string | null;
  requirement_id: string | null;
  client_name: string;
  response_text: string;
  response_language: string;
  additional_notes: string | null;
  revalidation_summary: Record<string, unknown>;
  review_status: "PENDING_OWNER_REVIEW" | "ACCEPTED" | "REJECTED";
  created_at: string;
}

export interface ClientApprovalItem {
  id: string;
  project_id: string;
  share_link_id: string | null;
  artifact_type: "SCOPE" | "PROPOSAL";
  artifact_version_id: string | null;
  version_number: number | null;
  decision: "APPROVED" | "REJECTED";
  client_name: string;
  comment: string | null;
  created_at: string;
}

export interface ClientActivityData {
  share_links: ShareLink[];
  responses: ClientResponseItem[];
  approvals: ClientApprovalItem[];
}

export interface PortalRequirementPublic {
  id: string;
  code: string;
  title: string;
  description: string;
  category: RequirementCategory;
  status: RequirementStatus;
  human_review_status: HumanReviewStatus;
  confidence_score: number;
  source_evidence: string | null;
  original_text?: string | null;
  original_language: string;
  language_confidence: number;
  english_interpretation?: string | null;
  suggested_clarification?: string | null;
  needs_human_review: boolean;
}

export interface PortalQuestionPublic {
  id: string;
  requirement_id: string | null;
  related_requirement_code: string | null;
  question_text: string;
  question_text_en?: string | null;
  preferred_language: string;
  priority: QuestionPriority;
  explanation: string;
  suggested_options: string[];
  user_answer: string | null;
  status: QuestionStatus;
}

export interface PublicPortalView {
  project_id: string;
  title: string;
  status: ProjectStatus;
  project_summary: string;
  detected_language: string;
  language_confidence: number;
  preferred_client_language: string;
  client_name: string;
  expires_at: string;
  completeness: CompletenessBreakdown;
  confirmed_requirements: PortalRequirementPublic[];
  attention_requirements: PortalRequirementPublic[];
  questions: PortalQuestionPublic[];
  latest_scope: ScopeVersion | null;
  latest_proposal: ProposalVersion | null;
  recent_responses: ClientResponseItem[];
  recent_approvals: ClientApprovalItem[];
}

export interface PortalSubmitResult {
  message: string;
  updated_requirements_count: number;
  reanalysed_requirements_count: number;
  completeness: CompletenessBreakdown;
  scope_impact_notes: string[];
  proposal_impact_notes: string[];
  requires_owner_review: boolean;
  portal: PublicPortalView;
}

export interface RequirementVersionItem {
  id: string;
  project_id: string;
  version_number: number;
  trigger_event: string;
  requirements_count: number;
  requirements_snapshot: Array<Record<string, unknown>>;
  created_at: string;
}

export interface RequirementDiffItem {
  code: string;
  change_type: "ADDED" | "REMOVED" | "MODIFIED" | "UNCHANGED";
  title: string;
  previous: Record<string, unknown> | null;
  current: Record<string, unknown> | null;
  changed_fields: string[];
  resolved_ambiguity: boolean;
  newly_introduced_conflict: boolean;
  source_evidence: string | null;
  source_span: { start: number; end: number } | null;
}

export interface SectionDiffItem {
  section: string;
  change_type: "ADDED" | "REMOVED" | "MODIFIED" | "UNCHANGED";
  before_items: string[];
  after_items: string[];
  added_items: string[];
  removed_items: string[];
}

export interface VersionCompareData {
  project_id: string;
  requirement_versions: RequirementVersionItem[];
  from_req_version: number | null;
  to_req_version: number | null;
  added_requirements: RequirementDiffItem[];
  removed_requirements: RequirementDiffItem[];
  modified_requirements: RequirementDiffItem[];
  unchanged_requirements: RequirementDiffItem[];
  resolved_ambiguities: RequirementDiffItem[];
  newly_introduced_conflicts: RequirementDiffItem[];
  brief_comparison: SectionDiffItem[];
  scope_comparison: SectionDiffItem[];
  proposal_comparison: SectionDiffItem[];
}

export interface ReviewerCommentItem {
  id: string;
  project_id: string;
  requirement_id: string | null;
  author_name: string;
  comment_text: string;
  source_quote: string | null;
  status: "OPEN" | "RESOLVED";
  resolved_at: string | null;
  created_at: string;
}

export interface ChangeImpactItem {
  code: string;
  title: string;
  change_type: string;
  original_summary: string | null;
  updated_summary: string | null;
  affected_dependencies: string[];
  affected_brief_sections: string[];
  affected_scope_areas: string[];
  affected_proposal_sections: string[];
  workload_impact: string;
}

export interface ChangeImpactSummary {
  overview: string;
  added_count: number;
  modified_count: number;
  removed_count: number;
  dependency_ripple_count: number;
  affected_brief_sections: string[];
  affected_scope_areas: string[];
  affected_proposal_sections: string[];
  workload_estimate_note: string;
  client_approval_required: boolean;
  human_review_required: boolean;
  items: ChangeImpactItem[];
}

export interface ChangeImpactRecord {
  id: string;
  project_id: string;
  from_version: number | null;
  to_version: number | null;
  baseline_request_text: string;
  updated_request_text: string;
  summary: ChangeImpactSummary;
  created_at: string;
}

export interface NotificationPreference {
  project_id: string;
  client_email: string | null;
  client_whatsapp: string | null;
  email_enabled: boolean;
  whatsapp_enabled: boolean;
  whatsapp_consent: boolean;
  reminder_hours: number;
  last_reminded_at: string | null;
  email_provider_configured: boolean;
  whatsapp_provider_configured: boolean;
}

export interface CommunicationLogItem {
  id: string;
  project_id: string;
  channel: string;
  event_type: string;
  recipient: string;
  subject: string | null;
  message_body: string;
  portal_url: string | null;
  status: string;
  provider_message_id: string | null;
  retry_count: number;
  error_message: string | null;
  created_at: string;
}

export interface NotificationDispatchSummary {
  email_provider_configured: boolean;
  whatsapp_provider_configured: boolean;
  logs: CommunicationLogItem[];
}
