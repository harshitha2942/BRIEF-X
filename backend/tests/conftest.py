import os
import sys
from pathlib import Path
from typing import Type, TypeVar

import pytest
from fastapi.testclient import TestClient
from pydantic import BaseModel

# Ensure backend/ is importable
BACKEND_DIR = Path(__file__).resolve().parent.parent
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.core.errors import AIProviderUnavailableError, AIResponseValidationError
from app.db.factory import get_repository
from app.db.sqlite_repo import SQLiteRepository
from app.main import app
from app.models.schemas import (
    LLMAnalysisPayload,
    LLMBriefPayload,
    LLMClarificationQuestion,
    LLMExtractedRequirement,
    LLMNormalizedText,
    LLMProposalPayload,
    LLMScopePayload,
    LLMScopeSuggestion,
    QuestionPriority,
    RequirementCategory,
    RequirementStatus,
)
from app.services.ai.base import LLMProvider
from app.services.ai.factory import get_llm_provider

T = TypeVar("T", bound=BaseModel)


class DeterministicCaseLLM(LLMProvider):
    """Test double returning structured payloads tailored to Test Cases 1, 2, 3, or custom cases."""

    def __init__(self, mode: str = "ecommerce") -> None:
        self.mode = mode

    @property
    def provider_name(self) -> str:
        return "test-gemini-mock"

    def generate_structured(
        self,
        system_prompt: str,
        user_prompt: str,
        response_model: Type[T],
    ) -> T:
        if self.mode == "unavailable":
            raise AIProviderUnavailableError(
                "Gemini API unavailable in test simulation. Your original request has been preserved."
            )
        if self.mode == "invalid_json":
            raise AIResponseValidationError(
                "AI returned invalid JSON in test simulation. Your original request has been preserved."
            )

        if response_model is LLMNormalizedText:
            return response_model(normalized_text=user_prompt)

        if response_model is LLMBriefPayload:
            return response_model(
                project_overview="Structured brief generated for test project.",
                project_objectives=["Deliver clarified project scope."],
                confirmed_scope=[],
                functional_requirements=[],
                non_functional_requirements=[],
                user_roles=[],
                deliverables=[],
                constraints=[],
                dependencies=[],
                assumptions_requiring_approval=[],
                acceptance_criteria=[],
            )

        if response_model is LLMScopePayload:
            return response_model(
                scope_summary="Scope derived strictly from approved/confirmed requirements.",
                included_features=[],
                included_functionalities=[],
                agreed_deliverables=[],
                explicitly_excluded=[],
                not_in_approved_scope=[],
                additional_requirements=[
                    LLMScopeSuggestion(
                        title="AI-Suggested Loyalty Points",
                        description="Optional rewards engine suggested for future engagement.",
                        impact_note="Adds complexity and ~2 weeks development time.",
                    )
                ],
            )

        if response_model is LLMProposalPayload:
            # Deliberately supply mock price/timeline here to test deterministic anti-hallucination guard!
            return response_model(
                proposal_title="E-Commerce Platform Proposal",
                project_overview="Proposal built from approved brief and scope.",
                project_objectives=["Launch confirmed MVP features."],
                approved_project_scope=[],
                included_features=[],
                excluded_features=[],
                optional_features=["AI-Suggested Loyalty Points"],
                deliverables=[],
                client_responsibilities=["Provide product catalog and feedback."],
                developer_responsibilities=["Deliver confirmed features cleanly."],
                timeline_and_milestones=["Invented 4-week sprint"],
                estimated_cost="$99,000 invented",
                terms_and_conditions=["Scope changes require written sign-off."],
            )

        if response_model is LLMAnalysisPayload:
            if self.mode == "contradiction":
                return self._contradiction_payload()
            if self.mode == "hospital":
                return self._hospital_payload()
            if self.mode == "unverified_evidence":
                return self._unverified_evidence_payload()
            if self.mode == "duplicates":
                return self._duplicates_payload()
            return self._ecommerce_payload()

        raise RuntimeError(f"Unexpected response_model in mock: {response_model}")

    @staticmethod
    def _ecommerce_payload() -> LLMAnalysisPayload:
        return LLMAnalysisPayload(
            normalized_text="Build an e-commerce website with login, payment, products and delivery. I need it quickly.",
            requirements=[
                LLMExtractedRequirement(
                    code="REQ-001",
                    title="User Login",
                    description="Users can authenticate and log into the e-commerce website.",
                    category=RequirementCategory.FUNCTIONAL,
                    status=RequirementStatus.CONFIRMED,
                    confidence_score=0.95,
                    source_evidence="login",
                    classification_reason="Explicitly stated in the request.",
                    is_inferred=False,
                ),
                LLMExtractedRequirement(
                    code="REQ-002",
                    title="Product Listings",
                    description="Website displays products available for purchase.",
                    category=RequirementCategory.FUNCTIONAL,
                    status=RequirementStatus.CONFIRMED,
                    confidence_score=0.94,
                    source_evidence="products",
                    classification_reason="Explicitly stated in the request.",
                    is_inferred=False,
                ),
                LLMExtractedRequirement(
                    code="REQ-003",
                    title="Payment Method & Gateway",
                    description="Checkout payment processing is requested without specifying gateways or currencies.",
                    category=RequirementCategory.FUNCTIONAL,
                    status=RequirementStatus.AMBIGUOUS,
                    confidence_score=0.78,
                    source_evidence="payment",
                    classification_reason="Mentioned as 'payment' without gateway, currency, or payment methods.",
                    suggested_clarification="Which payment gateways and methods (Stripe, Razorpay, cards, UPI) are required?",
                    is_inferred=False,
                ),
                LLMExtractedRequirement(
                    code="REQ-004",
                    title="Delivery Tracking & Fulfillment",
                    description="Order delivery is requested without shipping rules or real-time tracking scope.",
                    category=RequirementCategory.FUNCTIONAL,
                    status=RequirementStatus.AMBIGUOUS,
                    confidence_score=0.76,
                    source_evidence="delivery",
                    classification_reason="Mentioned as 'delivery' without carrier, region, or tracking requirements.",
                    suggested_clarification="Does delivery include live shipment tracking, local couriers, or third-party carrier APIs?",
                    is_inferred=False,
                ),
                LLMExtractedRequirement(
                    code="REQ-005",
                    title="Admin Product Management",
                    description="Administrative interface to create, edit, and manage product catalog and inventory.",
                    category=RequirementCategory.FUNCTIONAL,
                    status=RequirementStatus.MISSING,
                    confidence_score=0.82,
                    source_evidence=None,
                    classification_reason="E-commerce products require catalog management, which is not specified in the request.",
                    suggested_clarification="Who manages products and inventory, and is an admin dashboard required?",
                    is_inferred=True,
                ),
                LLMExtractedRequirement(
                    code="REQ-006",
                    title="Target Launch Date",
                    description="Concrete delivery deadline is missing; request only says 'quickly'.",
                    category=RequirementCategory.DEADLINE,
                    status=RequirementStatus.MISSING,
                    confidence_score=0.85,
                    source_evidence=None,
                    classification_reason="Client wrote 'quickly' with no specific launch date or milestone schedule.",
                    suggested_clarification="What is your target launch date or MVP release window?",
                    is_inferred=True,
                ),
            ],
            questions=[
                LLMClarificationQuestion(
                    related_requirement_code="REQ-003",
                    question_text="Which payment methods and gateways should be supported at launch?",
                    priority=QuestionPriority.CRITICAL,
                    impact_dimensions=["scope", "cost", "dependency"],
                    explanation="Payment integration drives compliance, checkout flow, and third-party setup.",
                    suggested_options=["Stripe (Cards/Wallets)", "Razorpay (UPI/Cards)", "Cash on Delivery only"],
                ),
                LLMClarificationQuestion(
                    related_requirement_code="REQ-006",
                    question_text="What is your target launch date for the MVP?",
                    priority=QuestionPriority.HIGH,
                    impact_dimensions=["delivery", "scope"],
                    explanation="Clarifies 'quickly' into an actionable milestone schedule.",
                    suggested_options=["4 weeks", "8 weeks", "12 weeks"],
                ),
            ],
        )

    @staticmethod
    def _contradiction_payload() -> LLMAnalysisPayload:
        return LLMAnalysisPayload(
            normalized_text="The application must be public, but only registered users can access any page.",
            requirements=[
                LLMExtractedRequirement(
                    code="REQ-001",
                    title="Public Application Access",
                    description="The application is expected to be publicly accessible.",
                    category=RequirementCategory.NON_FUNCTIONAL,
                    status=RequirementStatus.CONFLICTING,
                    confidence_score=0.72,
                    source_evidence="application must be public",
                    classification_reason="Public accessibility conflicts with restricting every page unless public landing pages are separated from protected pages.",
                    suggested_clarification="Should marketing/landing pages be public while app pages require registration?",
                    conflict_with_codes=["REQ-002"],
                    is_inferred=False,
                ),
                LLMExtractedRequirement(
                    code="REQ-002",
                    title="Registered-Only Page Access",
                    description="Only registered users can access any page.",
                    category=RequirementCategory.CONSTRAINT,
                    status=RequirementStatus.CONFLICTING,
                    confidence_score=0.74,
                    source_evidence="only registered users can access any page",
                    classification_reason="Conflicts with the public access statement; may be reconciled with public landing vs protected routes.",
                    suggested_clarification="Which routes should remain unauthenticated (login/signup/landing)?",
                    conflict_with_codes=["REQ-001"],
                    is_inferred=False,
                ),
            ],
            questions=[
                LLMClarificationQuestion(
                    related_requirement_code="REQ-001",
                    question_text="Should public users see a landing/login page while internal application pages require registration?",
                    priority=QuestionPriority.CRITICAL,
                    impact_dimensions=["scope", "dependency"],
                    explanation="Resolves the apparent contradiction between public availability and registered-only access.",
                    suggested_options=["Public landing + protected app", "Invite-only closed portal"],
                )
            ],
        )

    @staticmethod
    def _hospital_payload() -> LLMAnalysisPayload:
        return LLMAnalysisPayload(
            normalized_text="Build a mobile-friendly hospital appointment application.",
            requirements=[
                LLMExtractedRequirement(
                    code="REQ-001",
                    title="Mobile-Friendly Interface",
                    description="The hospital appointment application must be mobile-friendly.",
                    category=RequirementCategory.NON_FUNCTIONAL,
                    status=RequirementStatus.CONFIRMED,
                    confidence_score=0.92,
                    source_evidence="mobile-friendly",
                    classification_reason="Explicitly requested in the client prompt.",
                    is_inferred=False,
                ),
                LLMExtractedRequirement(
                    code="REQ-002",
                    title="Appointment Booking Workflow",
                    description="Step-by-step workflow for scheduling, rescheduling, and cancelling appointments.",
                    category=RequirementCategory.FUNCTIONAL,
                    status=RequirementStatus.MISSING,
                    confidence_score=0.84,
                    source_evidence=None,
                    classification_reason="Not detailed in the request; inferred as essential for an appointment application.",
                    suggested_clarification="What is the exact booking, confirmation, and cancellation workflow?",
                    is_inferred=True,
                ),
                LLMExtractedRequirement(
                    code="REQ-003",
                    title="User Roles (Patient, Doctor, Staff)",
                    description="Defined roles and permissions for patients, doctors, and hospital receptionists.",
                    category=RequirementCategory.USER_ROLE,
                    status=RequirementStatus.MISSING,
                    confidence_score=0.81,
                    source_evidence=None,
                    classification_reason="No user roles are explicitly specified.",
                    suggested_clarification="Which user roles (Patient, Doctor, Receptionist, Admin) need accounts?",
                    is_inferred=True,
                ),
            ],
            questions=[],
        )

    @staticmethod
    def _unverified_evidence_payload() -> LLMAnalysisPayload:
        return LLMAnalysisPayload(
            normalized_text="Build a simple note taking app.",
            requirements=[
                LLMExtractedRequirement(
                    code="REQ-001",
                    title="Note Taking",
                    description="Users can create notes.",
                    category=RequirementCategory.FUNCTIONAL,
                    status=RequirementStatus.CONFIRMED,
                    confidence_score=0.9,
                    source_evidence="note taking app",
                    classification_reason="Explicitly stated.",
                    is_inferred=False,
                ),
                LLMExtractedRequirement(
                    code="REQ-002",
                    title="Hallucinated Blockchain Sync",
                    description="Syncs notes to blockchain.",
                    category=RequirementCategory.FUNCTIONAL,
                    status=RequirementStatus.CONFIRMED,
                    confidence_score=0.9,
                    source_evidence="smart contract ledger sync",
                    classification_reason="Claimed confirmed without real text match.",
                    is_inferred=False,
                ),
            ],
            questions=[],
        )

    @staticmethod
    def _duplicates_payload() -> LLMAnalysisPayload:
        return LLMAnalysisPayload(
            normalized_text="Build a task portal with user authentication and login.",
            requirements=[
                LLMExtractedRequirement(
                    code="REQ-001",
                    title="User Authentication Login",
                    description="Users log into the task portal using email and password.",
                    category=RequirementCategory.FUNCTIONAL,
                    status=RequirementStatus.CONFIRMED,
                    confidence_score=0.91,
                    source_evidence="user authentication",
                    classification_reason="Explicitly stated.",
                    is_inferred=False,
                ),
                LLMExtractedRequirement(
                    code="REQ-002",
                    title="User Authentication Login",
                    description="Users log into the task portal using email and password.",
                    category=RequirementCategory.FUNCTIONAL,
                    status=RequirementStatus.CONFIRMED,
                    confidence_score=0.89,
                    source_evidence="login",
                    classification_reason="Explicitly stated.",
                    is_inferred=False,
                ),
            ],
            questions=[],
        )


@pytest.fixture()
def client(tmp_path: Path):
    db_file = tmp_path / "test_briefready.db"
    repo = SQLiteRepository(db_path=str(db_file))
    app.dependency_overrides[get_repository] = lambda: repo
    app.dependency_overrides[get_llm_provider] = lambda: DeterministicCaseLLM("ecommerce")
    with TestClient(app) as tc:
        yield tc
    app.dependency_overrides.clear()


def register_and_auth(client: TestClient, email: str, password: str = "StrongPass123!", full_name: str = "Test User") -> dict:
    resp = client.post(
        "/api/auth/signup",
        json={"email": email, "password": password, "full_name": full_name},
    )
    assert resp.status_code == 201, resp.text
    data = resp.json()
    return {"headers": {"Authorization": f"Bearer {data['access_token']}"}, "user": data["user"]}
