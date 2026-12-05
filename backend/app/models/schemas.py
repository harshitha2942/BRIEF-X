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


class LLMClarificationQuestion(BaseModel):
    related_requirement_code: Optional[str] = Field(default=None, max_length=32)
    question_text: str = Field(..., min_length=5, max_length=1000)
    priority: QuestionPriority
    impact_dimensions: List[str] = Field(default_factory=list)
    explanation: str = Field(..., min_length=3, max_length=1000)
    suggested_options: List[str] = Field(default_factory=list)


class LLMAnalysisPayload(BaseModel):
    normalized_text: str = Field(..., min_length=1)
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
