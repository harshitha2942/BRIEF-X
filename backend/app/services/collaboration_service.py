import hashlib
import secrets
from datetime import datetime, timedelta, timezone
from typing import Any, Dict, List, Optional, Tuple

from app.core.config import get_settings
from app.core.errors import AuthenticationError, NotFoundError, ValidationFailureError
from app.db.base import DatabaseRepository
from app.models.schemas import (
    ClientApprovalOut,
    ClientResponseOut,
    PortalApprovalSubmitRequest,
    PortalClarificationSubmitRequest,
    PortalQuestionPublicOut,
    PortalRequirementPublicOut,
    PortalSubmitResultOut,
    ProjectStatus,
    PublicPortalViewOut,
)
from app.services.validation_service import ValidationService


def _parse_dt(val: Any) -> datetime:
    if isinstance(val, datetime):
        return val if val.tzinfo else val.replace(tzinfo=timezone.utc)
    s = str(val).replace("Z", "+00:00")
    dt = datetime.fromisoformat(s)
    return dt if dt.tzinfo else dt.replace(tzinfo=timezone.utc)


class CollaborationService:
    """Secure token sharing, sanitized client portal view, and automatic revalidation."""

    def __init__(self, validator: ValidationService | None = None) -> None:
        self.validator = validator or ValidationService()

    @staticmethod
    def hash_token(raw_token: str) -> str:
        return hashlib.sha256(raw_token.encode("utf-8")).hexdigest()

    @classmethod
    def generate_share_token(cls) -> Tuple[str, str, str]:
        raw_token = secrets.token_urlsafe(32)
        return raw_token, cls.hash_token(raw_token), raw_token[:8]

    @staticmethod
    def build_portal_url(raw_token: str, request_origin: Optional[str] = None) -> str:
        settings = get_settings()
        base = settings.resolve_frontend_base_url(request_origin)
        if not base:
            return f"/portal/{raw_token}"
        return f"{base}/portal/{raw_token}"

    def validate_share_token(
        self, repo: DatabaseRepository, raw_token: str, record_access: bool = True
    ) -> Dict[str, Any]:
        token_clean = (raw_token or "").strip()
        if len(token_clean) < 16:
            raise AuthenticationError("Invalid client portal link token.")
        token_hash = self.hash_token(token_clean)
        link = repo.get_share_link_by_token_hash(token_hash)
        if not link:
            raise NotFoundError("Client portal link not found or invalid.")

        if link.get("revoked_at"):
            raise AuthenticationError("This client portal link has been revoked by the project owner.")

        now = datetime.now(timezone.utc)
        if _parse_dt(link["expires_at"]) <= now:
            repo.create_audit_log(
                user_id=link["user_id"],
                project_id=link["project_id"],
                event_type="PORTAL_LINK_EXPIRED_ACCESS",
                summary=f"Rejected access to expired share link ({link.get('token_prefix', '')}...).",
            )
            raise AuthenticationError("This client portal link has expired. Request a new link from the project owner.")

        if record_access:
            updated = repo.update_share_link(
                link["id"],
                {
                    "last_accessed_at": now.isoformat(),
                    "access_count": int(link.get("access_count", 0)) + 1,
                },
            )
            if updated:
                link = updated
            repo.create_audit_log(
                user_id=link["user_id"],
                project_id=link["project_id"],
                event_type="PORTAL_ACCESSED",
                summary=f"Client portal accessed via link ({link.get('token_prefix', '')}...).",
                metadata={"share_link_id": link["id"]},
            )
        return link

    def build_public_portal_view(
        self, repo: DatabaseRepository, link: Dict[str, Any]
    ) -> PublicPortalViewOut:
        project_id = link["project_id"]
        owner_id = link["user_id"]
        project = repo.get_project_for_user(project_id, owner_id)
        if not project:
            raise NotFoundError("Shared project no longer exists.")

        reqs = repo.list_requirements_for_project(project_id, owner_id)
        qs = repo.list_questions_for_project(project_id, owner_id)
        latest_brief = repo.get_latest_brief_version(project_id, owner_id)
        latest_scope = repo.get_latest_scope_version(project_id, owner_id)
        latest_proposal = repo.get_latest_proposal_version(project_id, owner_id)
        responses = repo.list_client_responses_for_project(project_id, owner_id)
        approvals = repo.list_client_approvals_for_project(project_id, owner_id)

        completeness = self.validator.calculate_completeness(reqs, qs)

        summary = ""
        if latest_brief and isinstance(latest_brief.get("content"), dict):
            summary = latest_brief["content"].get("project_overview") or ""
        if not summary:
            summary = (project.get("normalized_request") or project.get("raw_request") or "")[:600]

        public_reqs = [
            PortalRequirementPublicOut(
                id=r["id"],
                code=r["code"],
                title=r["title"],
                description=r["description"],
                category=r["category"],
                status=r["status"],
                human_review_status=r.get("human_review_status", "PENDING"),
                confidence_score=float(r.get("confidence_score", 0.0)),
                source_evidence=r.get("source_evidence"),
                original_text=r.get("original_text"),
                original_language=r.get("original_language", "en"),
                language_confidence=float(r.get("language_confidence", 1.0)),
                english_interpretation=r.get("english_interpretation"),
                suggested_clarification=r.get("suggested_clarification"),
                needs_human_review=bool(r.get("needs_human_review", False)),
            )
            for r in reqs
        ]
        confirmed = [r for r in public_reqs if r.status == "CONFIRMED"]
        attention = [r for r in public_reqs if r.status != "CONFIRMED"]

        public_qs = [
            PortalQuestionPublicOut(
                id=q["id"],
                requirement_id=q.get("requirement_id"),
                related_requirement_code=q.get("related_requirement_code"),
                question_text=q["question_text"],
                question_text_en=q.get("question_text_en"),
                preferred_language=q.get("preferred_language", "en"),
                priority=q["priority"],
                explanation=q["explanation"],
                suggested_options=q.get("suggested_options") or [],
                user_answer=q.get("user_answer"),
                status=q.get("status", "OPEN"),
            )
            for q in qs
        ]

        return PublicPortalViewOut(
            project_id=project["id"],
            title=project["title"],
            status=project["status"],
            project_summary=summary,
            detected_language=project.get("detected_language", "en"),
            language_confidence=float(project.get("language_confidence", 1.0)),
            preferred_client_language=link.get("preferred_language") or project.get("preferred_client_language", "en"),
            client_name=link.get("client_name") or "",
            expires_at=link["expires_at"],
            completeness=completeness,
            confirmed_requirements=confirmed,
            attention_requirements=attention,
            questions=public_qs,
            latest_scope=latest_scope,
            latest_proposal=latest_proposal,
            recent_responses=[ClientResponseOut(**r) for r in responses[:20]],
            recent_approvals=[ClientApprovalOut(**a) for a in approvals[:20]],
        )

    def submit_client_clarifications(
        self,
        repo: DatabaseRepository,
        link: Dict[str, Any],
        payload: PortalClarificationSubmitRequest,
    ) -> PortalSubmitResultOut:
        if not payload.answers and not (payload.additional_information and payload.additional_information.strip()):
            raise ValidationFailureError("Provide at least one clarification answer or additional information.")

        project_id = link["project_id"]
        owner_id = link["user_id"]
        project = repo.get_project_for_user(project_id, owner_id)
        if not project:
            raise NotFoundError("Shared project not found.")

        client_label = (payload.client_name or link.get("client_name") or "Client").strip()
        resp_lang = (payload.response_language or link.get("preferred_language") or "en").strip().lower()
        questions = repo.list_questions_for_project(project_id, owner_id)
        q_by_id = {q["id"]: q for q in questions}

        answered_codes: List[str] = []
        for ans in payload.answers:
            q = q_by_id.get(ans.question_id)
            if not q:
                continue
            clean_answer = ans.answer.strip()
            if not clean_answer:
                continue
            repo.update_question(
                q["id"],
                owner_id,
                {"user_answer": clean_answer, "status": "ANSWERED"},
            )
            if q.get("related_requirement_code"):
                answered_codes.append(q["related_requirement_code"])
            repo.create_client_response(
                project_id=project_id,
                user_id=owner_id,
                share_link_id=link["id"],
                question_id=q["id"],
                requirement_id=q.get("requirement_id"),
                client_name=client_label,
                response_text=clean_answer,
                response_language=resp_lang,
                additional_notes=payload.additional_information.strip() if payload.additional_information else None,
                revalidation_summary={"related_requirement_code": q.get("related_requirement_code")},
            )

        extra_info = (payload.additional_information or "").strip()
        if extra_info and not payload.answers:
            repo.create_client_response(
                project_id=project_id,
                user_id=owner_id,
                share_link_id=link["id"],
                question_id=None,
                requirement_id=None,
                client_name=client_label,
                response_text=extra_info,
                response_language=resp_lang,
                additional_notes=extra_info,
                revalidation_summary={"type": "additional_information"},
            )

        # Automatic Revalidation (Human Review remains mandatory -> from_client_portal=True)
        reqs = repo.list_requirements_for_project(project_id, owner_id)
        refreshed_qs = repo.list_questions_for_project(project_id, owner_id)
        if extra_info:
            updated_raw = f"{project['raw_request']}\n\n[Client Portal Addition - {client_label}]: {extra_info}"
            project = repo.update_project(project_id, owner_id, {"raw_request": updated_raw}) or project

        updated_reqs, updated_qs, val_res = self.validator.validate_project(
            project, reqs, refreshed_qs, from_client_portal=True
        )

        reanalysed_count = 0
        for r in updated_reqs:
            orig_r = next((x for x in reqs if x["id"] == r["id"]), None)
            if orig_r and (
                orig_r["status"] != r["status"]
                or orig_r["description"] != r["description"]
                or orig_r.get("validation_flags") != r.get("validation_flags")
            ):
                reanalysed_count += 1
            repo.update_requirement(
                r["id"],
                owner_id,
                {
                    "status": r["status"],
                    "description": r["description"],
                    "source_evidence": r.get("source_evidence"),
                    "original_text": r.get("original_text"),
                    "source_span": r.get("source_span"),
                    "classification_reason": r["classification_reason"],
                    "confidence_score": r["confidence_score"],
                    "is_inferred": r.get("is_inferred", False),
                    "needs_human_review": r.get("needs_human_review", True),
                    "human_review_status": r.get("human_review_status", "NEEDS_REVIEW"),
                    "validation_flags": r.get("validation_flags", []),
                },
            )

        for q in updated_qs:
            repo.update_question(q["id"], owner_id, {"status": q["status"]})

        open_qs = sum(1 for q in updated_qs if q.get("status") == "OPEN")
        new_status = (
            ProjectStatus.NEEDS_CLARIFICATION.value
            if open_qs > 0 or val_res.completeness.needs_review_count > 0
            else ProjectStatus.VALIDATED.value
        )
        if project.get("status") == ProjectStatus.BRIEF_APPROVED.value:
            new_status = ProjectStatus.BRIEF_APPROVED.value

        repo.update_project(
            project_id,
            owner_id,
            {
                "status": new_status,
                "completeness_score": val_res.completeness.score,
                "completeness_breakdown": val_res.completeness.model_dump(),
            },
        )

        # Immutable requirement snapshot after client submission
        persisted_reqs = repo.list_requirements_for_project(project_id, owner_id)
        repo.create_requirement_version(
            project_id=project_id,
            user_id=owner_id,
            trigger_event="CLIENT_REVALIDATION",
            requirements_snapshot=persisted_reqs,
        )

        # Identify scope & proposal impact notes without auto-publishing
        latest_scope = repo.get_latest_scope_version(project_id, owner_id)
        latest_proposal = repo.get_latest_proposal_version(project_id, owner_id)
        scope_impact_notes: List[str] = []
        proposal_impact_notes: List[str] = []
        if reanalysed_count > 0 or extra_info:
            if latest_scope:
                scope_impact_notes.append(
                    f"Scope v{latest_scope['version_number']} should be reviewed: {reanalysed_count} requirement(s) updated ({', '.join(answered_codes) or 'client addition'})."
                )
            else:
                scope_impact_notes.append("Generate Project Scope after owner reviews the newly clarified requirements.")
            if latest_proposal:
                proposal_impact_notes.append(
                    f"Proposal v{latest_proposal['version_number']} sections (Approved Scope, Deliverables, Timeline/Cost if changed) require owner review before re-approval."
                )

        repo.create_audit_log(
            user_id=owner_id,
            project_id=project_id,
            event_type="CLIENT_PORTAL_CLARIFICATION_SUBMITTED",
            summary=(
                f"Client '{client_label}' submitted {len(payload.answers)} answer(s)"
                + (" + additional details" if extra_info else "")
                + f". Automatic revalidation updated {reanalysed_count} requirement(s); owner review pending."
            ),
            metadata={
                "share_link_id": link["id"],
                "completeness_score": val_res.completeness.score,
                "scope_impact_notes": scope_impact_notes,
                "proposal_impact_notes": proposal_impact_notes,
            },
        )

        portal_view = self.build_public_portal_view(repo, link)
        return PortalSubmitResultOut(
            message="Responses saved and automatically revalidated. Changes are flagged for mandatory project owner review.",
            updated_requirements_count=val_res.updated_requirements_count,
            reanalysed_requirements_count=reanalysed_count,
            completeness=val_res.completeness,
            scope_impact_notes=scope_impact_notes,
            proposal_impact_notes=proposal_impact_notes,
            requires_owner_review=True,
            portal=portal_view,
        )

    def submit_client_approval(
        self,
        repo: DatabaseRepository,
        link: Dict[str, Any],
        payload: PortalApprovalSubmitRequest,
    ) -> PublicPortalViewOut:
        project_id = link["project_id"]
        owner_id = link["user_id"]
        client_label = (payload.client_name or link.get("client_name") or "Client").strip()

        if payload.artifact_type == "SCOPE":
            artifact = repo.get_latest_scope_version(project_id, owner_id)
            if not artifact:
                raise NotFoundError("No scope version exists yet to approve or reject.")
        else:
            artifact = repo.get_latest_proposal_version(project_id, owner_id)
            if not artifact:
                raise NotFoundError("No proposal version exists yet to approve or reject.")

        repo.create_client_approval(
            project_id=project_id,
            user_id=owner_id,
            share_link_id=link["id"],
            artifact_type=payload.artifact_type,
            artifact_version_id=artifact.get("id"),
            version_number=artifact.get("version_number"),
            decision=payload.decision,
            client_name=client_label,
            comment=(payload.comment or "").strip() or None,
        )

        repo.create_audit_log(
            user_id=owner_id,
            project_id=project_id,
            event_type=f"CLIENT_{payload.artifact_type}_{payload.decision}",
            summary=(
                f"Client '{client_label}' marked {payload.artifact_type} v{artifact.get('version_number')} as {payload.decision}."
            ),
            metadata={
                "share_link_id": link["id"],
                "artifact_type": payload.artifact_type,
                "version_number": artifact.get("version_number"),
                "decision": payload.decision,
            },
        )
        return self.build_public_portal_view(repo, link)
