from datetime import datetime
from enum import Enum
from typing import Any, Dict, List, Optional

from pydantic import BaseModel, Field, field_validator


class RequirementCategory(str, Enum):
    FUNCTIONAL = "FUNCTIONAL"
    NON_FUNCTIONAL = "NON_FUNCTIONAL"
    ENTITY = "ENTITY"
    CONSTRAINT = "CONSTRAINT"
    DELIVERABLE = "DELIVERABLE"
    USER_ROLE = "USER_ROLE"
    DEPENDENCY = "DEPENDENCY"
    DEADLINE = "DEADLINE"
    ACCEPTANCE_CRITERIA = "ACCEPTANCE_CRITERIA"


class RequirementStatus(str, Enum):
    CONFIRMED = "CONFIRMED"
    MISSING = "MISSING"
    AMBIGUOUS = "AMBIGUOUS"
    CONFLICTING = "CONFLICTING"


class HumanReviewStatus(str, Enum):
    PENDING = "PENDING"
    APPROVED = "APPROVED"
    REJECTED = "REJECTED"
    NEEDS_REVIEW = "NEEDS_REVIEW"


class QuestionPriority(str, Enum):
    CRITICAL = "CRITICAL"
    HIGH = "HIGH"
    MEDIUM = "MEDIUM"
    LOW = "LOW"


class QuestionStatus(str, Enum):
    OPEN = "OPEN"
    ANSWERED = "ANSWERED"
    SKIPPED = "SKIPPED"
    RESOLVED = "RESOLVED"


class BriefApprovalStatus(str, Enum):
    DRAFT = "DRAFT"
    PENDING_APPROVAL = "PENDING_APPROVAL"
    APPROVED = "APPROVED"


class ProjectStatus(str, Enum):
    DRAFT = "DRAFT"
    ANALYZED = "ANALYZED"
    NEEDS_CLARIFICATION = "NEEDS_CLARIFICATION"
    VALIDATED = "VALIDATED"
    BRIEF_APPROVED = "BRIEF_APPROVED"
    ANALYSIS_FAILED = "ANALYSIS_FAILED"


# --- Auth ---
class SignupRequest(BaseModel):
    email: str = Field(..., min_length=5, max_length=255)
    password: str = Field(..., min_length=8, max_length=128)
    full_name: str = Field(default="", max_length=120)

    @field_validator("email")
    @classmethod
    def validate_email(cls, v: str) -> str:
        cleaned = v.strip().lower()
        if "@" not in cleaned or "." not in cleaned.split("@")[-1]:
            raise ValueError("Please provide a valid email address.")
        return cleaned


class LoginRequest(BaseModel):
    email: str = Field(..., min_length=5, max_length=255)
    password: str = Field(..., min_length=1, max_length=128)

    @field_validator("email")
    @classmethod
    def normalize_email(cls, v: str) -> str:
        return v.strip().lower()


class UserOut(BaseModel):
    id: str
    email: str
    full_name: str = ""
    created_at: datetime
    is_demo: bool = False


class AuthResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserOut


# --- Projects & Documents ---
class DocumentAttachInput(BaseModel):
    filename: str = Field(..., min_length=1, max_length=255)
    file_type: str = Field(..., pattern="^(txt|pdf|docx)$")
    file_size_bytes: int = Field(..., gt=0, le=5242880)
    extracted_text: str = Field(..., min_length=10, max_length=50000)


class ExtractDocumentResponse(BaseModel):
    filename: str
    file_type: str
    file_size_bytes: int
    extracted_text: str


class ProjectCreateRequest(BaseModel):
    title: str = Field(..., min_length=2, max_length=200)
    raw_request: str = Field(..., min_length=10, max_length=50000)
    document: Optional[DocumentAttachInput] = None

    @field_validator("title", "raw_request")
    @classmethod
    def strip_and_require_non_empty(cls, v: str) -> str:
        cleaned = v.strip()
        if not cleaned:
            raise ValueError("Field cannot be empty or whitespace only.")
        return cleaned


class DocumentOut(BaseModel):
    id: str
    project_id: str
    filename: str
    file_type: str
    file_size_bytes: int
    extracted_text: str
    created_at: datetime


class ProjectOut(BaseModel):
    id: str
    user_id: str
    title: str
    raw_request: str
    normalized_request: Optional[str] = None
    status: ProjectStatus
    completeness_score: float = 0.0
    completeness_breakdown: Dict[str, Any] = Field(default_factory=dict)
    last_error: Optional[str] = None
    detected_language: str = "en"
    language_confidence: float = 1.0
    preferred_client_language: str = "en"
    language_metadata: Dict[str, Any] = Field(default_factory=dict)
    created_at: datetime
    updated_at: datetime


class ProjectSummaryOut(ProjectOut):
    requirement_counts: Dict[str, int] = Field(default_factory=dict)
    open_questions_count: int = 0
    latest_brief_version: Optional[int] = None


# --- Requirements ---
class RequirementOut(BaseModel):
    id: str
    project_id: str
    code: str
    title: str
    description: str
    category: RequirementCategory
    status: RequirementStatus
    human_review_status: HumanReviewStatus = HumanReviewStatus.PENDING
    confidence_score: float = Field(ge=0.0, le=1.0)
    source_evidence: Optional[str] = None
    source_span: Optional[Dict[str, int]] = None
    classification_reason: str
    suggested_clarification: Optional[str] = None
    is_inferred: bool = False
    needs_human_review: bool = False
    validation_flags: List[str] = Field(default_factory=list)
    depends_on: List[str] = Field(default_factory=list)
    conflict_with: List[str] = Field(default_factory=list)
    original_text: Optional[str] = None
    original_language: str = "en"
    language_confidence: float = 1.0
    english_interpretation: Optional[str] = None
    created_at: datetime
    updated_at: datetime


class RequirementUpdateRequest(BaseModel):
    title: Optional[str] = Field(default=None, min_length=2, max_length=250)
    description: Optional[str] = Field(default=None, min_length=2, max_length=4000)
    status: Optional[RequirementStatus] = None
    human_review_status: Optional[HumanReviewStatus] = None
    decision_note: Optional[str] = Field(default=None, max_length=1000)


# --- Questions / Clarifications ---
class QuestionOut(BaseModel):
    id: str
    project_id: str
    requirement_id: Optional[str] = None
    related_requirement_code: Optional[str] = None
    question_text: str
    priority: QuestionPriority
    impact_dimensions: List[str] = Field(default_factory=list)
    explanation: str
    suggested_options: List[str] = Field(default_factory=list)
    user_answer: Optional[str] = None
    status: QuestionStatus = QuestionStatus.OPEN
    preferred_language: str = "en"
    question_text_en: Optional[str] = None
    created_at: datetime
    updated_at: datetime


class QuestionAnswerRequest(BaseModel):
    answer: Optional[str] = Field(default=None, max_length=4000)
    skip: bool = False


# --- Validation & Completeness ---
class CompletenessBreakdown(BaseModel):
    score: float
    total_requirements: int
    confirmed_count: int
    missing_count: int
    ambiguous_count: int
    conflicting_count: int
    needs_review_count: int
    open_questions_count: int
    answered_questions_count: int
    formula_description: str
    penalties: Dict[str, float] = Field(default_factory=dict)


class ValidationFinding(BaseModel):
    severity: str  # "WARNING" | "ERROR" | "INFO"
    rule: str
    message: str
    requirement_id: Optional[str] = None
    requirement_code: Optional[str] = None


class ValidationResultOut(BaseModel):
    project_id: str
    passed: bool
    findings: List[ValidationFinding] = Field(default_factory=list)
    updated_requirements_count: int = 0
    completeness: CompletenessBreakdown
    validated_at: datetime


# --- Analysis Response ---
class AnalysisOut(BaseModel):
    project: ProjectOut
    requirements: List[RequirementOut]
    questions: List[QuestionOut]
    validation: ValidationResultOut


# --- Briefs & Versions ---
class BriefContent(BaseModel):
    project_overview: str
    project_objectives: List[str] = Field(default_factory=list)
    confirmed_scope: List[str] = Field(default_factory=list)
    functional_requirements: List[str] = Field(default_factory=list)
    non_functional_requirements: List[str] = Field(default_factory=list)
    user_roles: List[str] = Field(default_factory=list)
    deliverables: List[str] = Field(default_factory=list)
    constraints: List[str] = Field(default_factory=list)
    dependencies: List[str] = Field(default_factory=list)
    unresolved_questions: List[str] = Field(default_factory=list)
    assumptions_requiring_approval: List[str] = Field(default_factory=list)
    acceptance_criteria: List[str] = Field(default_factory=list)
    approval_status: BriefApprovalStatus = BriefApprovalStatus.DRAFT


class BriefCreateOrUpdateRequest(BaseModel):
    content: Optional[BriefContent] = None
    approve: bool = False
    regenerate: bool = False
    decision_note: Optional[str] = Field(default=None, max_length=1000)


class BriefVersionOut(BaseModel):
    id: str
    project_id: str
    version_number: int
    approval_status: BriefApprovalStatus
    content: BriefContent
    created_by: str
    decision_note: Optional[str] = None
    created_at: datetime


# --- History / Decisions / Audit ---
class DecisionOut(BaseModel):
    id: str
    project_id: str
    requirement_id: Optional[str] = None
    user_id: str
    action: str
    previous_value: Optional[str] = None
    new_value: Optional[str] = None
    note: Optional[str] = None
    created_at: datetime


class AuditLogOut(BaseModel):
    id: str
    project_id: Optional[str] = None
    user_id: str
    event_type: str
    summary: str
    metadata: Dict[str, Any] = Field(default_factory=dict)
    created_at: datetime


class ProjectHistoryOut(BaseModel):
    project_id: str
    brief_versions: List[BriefVersionOut]
    decisions: List[DecisionOut]
    audit_logs: List[AuditLogOut]


# --- LLM Structured Output Schemas (validated strictly before saving) ---
class LLMNormalizedText(BaseModel):
    normalized_text: str = Field(..., min_length=1)
    language_notes: Optional[str] = None


class LLMExtractedRequirement(BaseModel):
    code: str = Field(..., min_length=2, max_length=32)
    title: str = Field(..., min_length=2, max_length=250)
    description: str = Field(..., min_length=3, max_length=2000)
    category: RequirementCategory
    status: RequirementStatus
    confidence_score: float = Field(..., ge=0.0, le=1.0)
    source_evidence: Optional[str] = Field(default=None, max_length=1500)
    classification_reason: str = Field(..., min_length=3, max_length=1500)
    suggested_clarification: Optional[str] = Field(default=None, max_length=1000)
    is_inferred: bool = False
    depends_on_codes: List[str] = Field(default_factory=list)
    conflict_with_codes: List[str] = Field(default_factory=list)
    original_text: Optional[str] = Field(default=None, max_length=2000)
    original_language: str = Field(default="en", max_length=16)
    english_interpretation: Optional[str] = Field(default=None, max_length=2000)


class LLMClarificationQuestion(BaseModel):
    related_requirement_code: Optional[str] = Field(default=None, max_length=32)
    question_text: str = Field(..., min_length=5, max_length=1000)
    question_text_en: Optional[str] = Field(default=None, max_length=1000)
    preferred_language: str = Field(default="en", max_length=16)
    priority: QuestionPriority
    impact_dimensions: List[str] = Field(default_factory=list)
    explanation: str = Field(..., min_length=3, max_length=1000)
    suggested_options: List[str] = Field(default_factory=list)


class LLMAnalysisPayload(BaseModel):
    normalized_text: str = Field(..., min_length=1)
    detected_language: str = Field(default="en", max_length=16)
    language_confidence: float = Field(default=1.0, ge=0.0, le=1.0)
    is_mixed_language: bool = False
    requirements: List[LLMExtractedRequirement] = Field(..., min_length=1)
    questions: List[LLMClarificationQuestion] = Field(default_factory=list)


class LLMConflictPair(BaseModel):
    code_a: str
    code_b: str
    explanation: str
    reconcilable: bool = False
    reconciliation_note: Optional[str] = None


class LLMConflictAnalysisPayload(BaseModel):
    conflicts: List[LLMConflictPair] = Field(default_factory=list)


class LLMBriefPayload(BaseModel):
    project_overview: str
    project_objectives: List[str] = Field(default_factory=list)
    confirmed_scope: List[str] = Field(default_factory=list)
    functional_requirements: List[str] = Field(default_factory=list)
    non_functional_requirements: List[str] = Field(default_factory=list)
    user_roles: List[str] = Field(default_factory=list)
    deliverables: List[str] = Field(default_factory=list)
    constraints: List[str] = Field(default_factory=list)
    dependencies: List[str] = Field(default_factory=list)
    assumptions_requiring_approval: List[str] = Field(default_factory=list)
    acceptance_criteria: List[str] = Field(default_factory=list)


# --- Project Scope Generator (Feature 1) ---
class ScopeApprovalStatus(str, Enum):
    DRAFT = "DRAFT"
    APPROVED = "APPROVED"


class AdditionalRequirementSuggestion(BaseModel):
    title: str = Field(..., min_length=2, max_length=250)
    description: str = Field(..., min_length=3, max_length=1500)
    impact_note: str = Field(
        default="May increase project complexity, cost, or development time.",
        max_length=500,
    )
    requires_separate_approval: bool = True
    ai_suggested: bool = True


class ScopeContent(BaseModel):
    scope_summary: str
    included_features: List[str] = Field(default_factory=list)
    included_functionalities: List[str] = Field(default_factory=list)
    agreed_deliverables: List[str] = Field(default_factory=list)
    explicitly_excluded: List[str] = Field(default_factory=list)
    not_in_approved_scope: List[str] = Field(default_factory=list)
    additional_requirements: List[AdditionalRequirementSuggestion] = Field(default_factory=list)
    unresolved_warnings: List[str] = Field(default_factory=list)


class ScopeCreateOrUpdateRequest(BaseModel):
    content: Optional[ScopeContent] = None
    approve: bool = False
    regenerate: bool = False
    decision_note: Optional[str] = Field(default=None, max_length=1000)


class ScopeVersionOut(BaseModel):
    id: str
    project_id: str
    version_number: int
    approval_status: ScopeApprovalStatus
    content: ScopeContent
    decision_note: Optional[str] = None
    approved_at: Optional[datetime] = None
    created_at: datetime


class LLMScopeSuggestion(BaseModel):
    title: str
    description: str
    impact_note: str = "May increase complexity, cost, or development time."


class LLMScopePayload(BaseModel):
    scope_summary: str
    included_features: List[str] = Field(default_factory=list)
    included_functionalities: List[str] = Field(default_factory=list)
    agreed_deliverables: List[str] = Field(default_factory=list)
    explicitly_excluded: List[str] = Field(default_factory=list)
    not_in_approved_scope: List[str] = Field(default_factory=list)
    additional_requirements: List[LLMScopeSuggestion] = Field(default_factory=list)


# --- Professional Proposal Generator (Feature 2) ---
class ProposalApprovalStatus(str, Enum):
    DRAFT = "DRAFT"
    APPROVED = "APPROVED"


class ProposalApprovalSection(BaseModel):
    approval_status: ProposalApprovalStatus = ProposalApprovalStatus.DRAFT
    scope_approval_status: str = "UNSPECIFIED"
    client_signoff_label: str = "Client Signature & Date: ________________________"
    provider_signoff_label: str = "Prepared By / Delivery Lead: ___________________"
    approved_at: Optional[datetime] = None
    notes: Optional[str] = None


class ProposalContent(BaseModel):
    proposal_title: str
    client_name: str = "To be confirmed"
    project_name: str
    project_overview: str
    project_objectives: List[str] = Field(default_factory=list)
    approved_project_scope: List[str] = Field(default_factory=list)
    included_features: List[str] = Field(default_factory=list)
    excluded_features: List[str] = Field(default_factory=list)
    optional_features: List[str] = Field(default_factory=list)
    deliverables: List[str] = Field(default_factory=list)
    client_responsibilities: List[str] = Field(default_factory=list)
    developer_responsibilities: List[str] = Field(default_factory=list)
    timeline_and_milestones: List[str] = Field(default_factory=lambda: ["To be confirmed"])
    estimated_cost: str = "To be confirmed"
    terms_and_conditions: List[str] = Field(default_factory=list)
    approval_section: ProposalApprovalSection = Field(default_factory=ProposalApprovalSection)


class ProposalCreateOrUpdateRequest(BaseModel):
    content: Optional[ProposalContent] = None
    client_name: Optional[str] = Field(default=None, max_length=200)
    estimated_cost: Optional[str] = Field(default=None, max_length=200)
    timeline_input: Optional[str] = Field(default=None, max_length=1000)
    approve: bool = False
    regenerate: bool = False
    decision_note: Optional[str] = Field(default=None, max_length=1000)


class ProposalVersionOut(BaseModel):
    id: str
    project_id: str
    scope_version_id: Optional[str] = None
    version_number: int
    approval_status: ProposalApprovalStatus
    content: ProposalContent
    decision_note: Optional[str] = None
    approved_at: Optional[datetime] = None
    created_at: datetime


class LLMProposalPayload(BaseModel):
    proposal_title: str
    project_overview: str
    project_objectives: List[str] = Field(default_factory=list)
    approved_project_scope: List[str] = Field(default_factory=list)
    included_features: List[str] = Field(default_factory=list)
    excluded_features: List[str] = Field(default_factory=list)
    optional_features: List[str] = Field(default_factory=list)
    deliverables: List[str] = Field(default_factory=list)
    client_responsibilities: List[str] = Field(default_factory=list)
    developer_responsibilities: List[str] = Field(default_factory=list)
    timeline_and_milestones: List[str] = Field(default_factory=list)
    estimated_cost: str = "To be confirmed"
    terms_and_conditions: List[str] = Field(default_factory=list)


# --- Round 3: Client Collaboration Portal ---
class ShareLinkCreateRequest(BaseModel):
    client_name: str = Field(default="", max_length=160)
    client_email: Optional[str] = Field(default=None, max_length=255)
    client_phone: Optional[str] = Field(default=None, max_length=40)
    preferred_language: str = Field(default="en", max_length=16)
    expires_in_hours: int = Field(default=72, ge=1, le=720)


class ShareLinkOut(BaseModel):
    id: str
    project_id: str
    token_prefix: str
    client_name: str = ""
    client_email: Optional[str] = None
    client_phone: Optional[str] = None
    preferred_language: str = "en"
    expires_at: datetime
    revoked_at: Optional[datetime] = None
    last_accessed_at: Optional[datetime] = None
    access_count: int = 0
    is_active: bool = True
    created_at: datetime


class ShareLinkCreatedOut(ShareLinkOut):
    share_token: str
    portal_url: str


class ClientResponseOut(BaseModel):
    id: str
    project_id: str
    share_link_id: Optional[str] = None
    question_id: Optional[str] = None
    requirement_id: Optional[str] = None
    client_name: str = ""
    response_text: str
    response_language: str = "en"
    additional_notes: Optional[str] = None
    revalidation_summary: Dict[str, Any] = Field(default_factory=dict)
    review_status: str = "PENDING_OWNER_REVIEW"
    created_at: datetime


class ClientResponseReviewRequest(BaseModel):
    review_status: str = Field(..., pattern="^(ACCEPTED|REJECTED)$")
    decision_note: Optional[str] = Field(default=None, max_length=1000)


class ClientApprovalOut(BaseModel):
    id: str
    project_id: str
    share_link_id: Optional[str] = None
    artifact_type: str
    artifact_version_id: Optional[str] = None
    version_number: Optional[int] = None
    decision: str
    client_name: str = ""
    comment: Optional[str] = None
    created_at: datetime


class PortalClarificationAnswerItem(BaseModel):
    question_id: str
    answer: str = Field(..., min_length=1, max_length=4000)


class PortalClarificationSubmitRequest(BaseModel):
    client_name: str = Field(default="", max_length=160)
    answers: List[PortalClarificationAnswerItem] = Field(default_factory=list)
    additional_information: Optional[str] = Field(default=None, max_length=10000)
    response_language: Optional[str] = Field(default=None, max_length=16)


class PortalApprovalSubmitRequest(BaseModel):
    artifact_type: str = Field(..., pattern="^(SCOPE|PROPOSAL)$")
    decision: str = Field(..., pattern="^(APPROVED|REJECTED)$")
    client_name: str = Field(default="", max_length=160)
    comment: Optional[str] = Field(default=None, max_length=2000)


class PortalRequirementPublicOut(BaseModel):
    id: str
    code: str
    title: str
    description: str
    category: RequirementCategory
    status: RequirementStatus
    human_review_status: HumanReviewStatus
    confidence_score: float
    source_evidence: Optional[str] = None
    original_text: Optional[str] = None
    original_language: str = "en"
    language_confidence: float = 1.0
    english_interpretation: Optional[str] = None
    suggested_clarification: Optional[str] = None
    needs_human_review: bool = False


class PortalQuestionPublicOut(BaseModel):
    id: str
    requirement_id: Optional[str] = None
    related_requirement_code: Optional[str] = None
    question_text: str
    question_text_en: Optional[str] = None
    preferred_language: str = "en"
    priority: QuestionPriority
    explanation: str
    suggested_options: List[str] = Field(default_factory=list)
    user_answer: Optional[str] = None
    status: QuestionStatus


class PublicPortalViewOut(BaseModel):
    project_id: str
    title: str
    status: ProjectStatus
    project_summary: str
    detected_language: str = "en"
    language_confidence: float = 1.0
    preferred_client_language: str = "en"
    client_name: str = ""
    expires_at: datetime
    completeness: CompletenessBreakdown
    confirmed_requirements: List[PortalRequirementPublicOut] = Field(default_factory=list)
    attention_requirements: List[PortalRequirementPublicOut] = Field(default_factory=list)
    questions: List[PortalQuestionPublicOut] = Field(default_factory=list)
    latest_scope: Optional[ScopeVersionOut] = None
    latest_proposal: Optional[ProposalVersionOut] = None
    recent_responses: List[ClientResponseOut] = Field(default_factory=list)
    recent_approvals: List[ClientApprovalOut] = Field(default_factory=list)


class PortalSubmitResultOut(BaseModel):
    message: str
    updated_requirements_count: int = 0
    reanalysed_requirements_count: int = 0
    completeness: CompletenessBreakdown
    scope_impact_notes: List[str] = Field(default_factory=list)
    proposal_impact_notes: List[str] = Field(default_factory=list)
    requires_owner_review: bool = True
    portal: PublicPortalViewOut


# --- Round 3: Version Comparison & Reviewer Comments ---
class RequirementVersionOut(BaseModel):
    id: str
    project_id: str
    version_number: int
    trigger_event: str
    requirements_count: int = 0
    requirements_snapshot: List[Dict[str, Any]] = Field(default_factory=list)
    created_at: datetime


class RequirementDiffItem(BaseModel):
    code: str
    change_type: str  # ADDED | REMOVED | MODIFIED | UNCHANGED
    title: str
    previous: Optional[Dict[str, Any]] = None
    current: Optional[Dict[str, Any]] = None
    changed_fields: List[str] = Field(default_factory=list)
    resolved_ambiguity: bool = False
    newly_introduced_conflict: bool = False
    source_evidence: Optional[str] = None
    source_span: Optional[Dict[str, int]] = None


class SectionDiffItem(BaseModel):
    section: str
    change_type: str  # ADDED | REMOVED | MODIFIED | UNCHANGED
    before_items: List[str] = Field(default_factory=list)
    after_items: List[str] = Field(default_factory=list)
    added_items: List[str] = Field(default_factory=list)
    removed_items: List[str] = Field(default_factory=list)


class VersionCompareOut(BaseModel):
    project_id: str
    requirement_versions: List[RequirementVersionOut] = Field(default_factory=list)
    from_req_version: Optional[int] = None
    to_req_version: Optional[int] = None
    added_requirements: List[RequirementDiffItem] = Field(default_factory=list)
    removed_requirements: List[RequirementDiffItem] = Field(default_factory=list)
    modified_requirements: List[RequirementDiffItem] = Field(default_factory=list)
    unchanged_requirements: List[RequirementDiffItem] = Field(default_factory=list)
    resolved_ambiguities: List[RequirementDiffItem] = Field(default_factory=list)
    newly_introduced_conflicts: List[RequirementDiffItem] = Field(default_factory=list)
    brief_comparison: List[SectionDiffItem] = Field(default_factory=list)
    scope_comparison: List[SectionDiffItem] = Field(default_factory=list)
    proposal_comparison: List[SectionDiffItem] = Field(default_factory=list)


class ReviewerCommentCreateRequest(BaseModel):
    requirement_id: str
    comment_text: str = Field(..., min_length=2, max_length=2000)
    source_quote: Optional[str] = Field(default=None, max_length=1000)


class ReviewerCommentUpdateRequest(BaseModel):
    status: str = Field(..., pattern="^(OPEN|RESOLVED)$")


class ReviewerCommentOut(BaseModel):
    id: str
    project_id: str
    requirement_id: Optional[str] = None
    author_name: str = ""
    comment_text: str
    source_quote: Optional[str] = None
    status: str = "OPEN"
    resolved_at: Optional[datetime] = None
    created_at: datetime


# --- Round 3: Requirement Change Impact Analysis ---
class ChangeImpactAnalyzeRequest(BaseModel):
    updated_request: str = Field(..., min_length=10, max_length=50000)
    apply_to_project: bool = False


class ChangeImpactItem(BaseModel):
    code: str
    title: str
    change_type: str  # ADDED | REMOVED | MODIFIED | DEPENDENCY_RIPPLE
    original_summary: Optional[str] = None
    updated_summary: Optional[str] = None
    affected_dependencies: List[str] = Field(default_factory=list)
    affected_brief_sections: List[str] = Field(default_factory=list)
    affected_scope_areas: List[str] = Field(default_factory=list)
    affected_proposal_sections: List[str] = Field(default_factory=list)
    workload_impact: str = "Requires human estimation"


class ChangeImpactSummary(BaseModel):
    overview: str
    added_count: int = 0
    modified_count: int = 0
    removed_count: int = 0
    dependency_ripple_count: int = 0
    affected_brief_sections: List[str] = Field(default_factory=list)
    affected_scope_areas: List[str] = Field(default_factory=list)
    affected_proposal_sections: List[str] = Field(default_factory=list)
    workload_estimate_note: str = "Requires human estimation"
    client_approval_required: bool = True
    human_review_required: bool = True
    items: List[ChangeImpactItem] = Field(default_factory=list)


class ChangeImpactRecordOut(BaseModel):
    id: str
    project_id: str
    from_version: Optional[int] = None
    to_version: Optional[int] = None
    baseline_request_text: str
    updated_request_text: str
    summary: ChangeImpactSummary
    created_at: datetime


# --- Round 3: Email, WhatsApp & Notification Management ---
class NotificationPreferenceUpdateRequest(BaseModel):
    client_email: Optional[str] = Field(default=None, max_length=255)
    client_whatsapp: Optional[str] = Field(default=None, max_length=40)
    email_enabled: bool = True
    whatsapp_enabled: bool = False
    whatsapp_consent: bool = False
    reminder_hours: int = Field(default=24, ge=1, le=720)


class NotificationPreferenceOut(BaseModel):
    project_id: str
    client_email: Optional[str] = None
    client_whatsapp: Optional[str] = None
    email_enabled: bool = True
    whatsapp_enabled: bool = False
    whatsapp_consent: bool = False
    reminder_hours: int = 24
    last_reminded_at: Optional[datetime] = None
    email_provider_configured: bool = False
    whatsapp_provider_configured: bool = False


class NotificationSendRequest(BaseModel):
    event_type: str = Field(
        default="CLARIFICATION_REQUEST",
        pattern="^(CLARIFICATION_REQUEST|SCOPE_APPROVAL_REQUEST|PROPOSAL_APPROVAL_REQUEST|PROJECT_UPDATE|PENDING_APPROVAL_REMINDER|LINK_EXPIRY_NOTICE)$",
    )
    channels: List[str] = Field(default_factory=lambda: ["EMAIL"])
    custom_message: Optional[str] = Field(default=None, max_length=2000)
    portal_url: Optional[str] = Field(default=None, max_length=1000)


class CommunicationLogOut(BaseModel):
    id: str
    project_id: str
    channel: str
    event_type: str
    recipient: str = ""
    subject: Optional[str] = None
    message_body: str
    portal_url: Optional[str] = None
    status: str
    provider_message_id: Optional[str] = None
    retry_count: int = 0
    error_message: Optional[str] = None
    created_at: datetime


class NotificationDispatchSummaryOut(BaseModel):
    email_provider_configured: bool
    whatsapp_provider_configured: bool
    logs: List[CommunicationLogOut] = Field(default_factory=list)
