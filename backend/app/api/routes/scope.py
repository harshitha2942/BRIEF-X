from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from typing import List, Optional

from fastapi import APIRouter, Body, Depends

from app.core.errors import NotFoundError
from app.core.security import get_current_user
from app.db.base import DatabaseRepository
from app.db.factory import get_repository
from app.models.schemas import (
    AdditionalRequirementSuggestion,
    ScopeApprovalStatus,
    ScopeCreateOrUpdateRequest,
    ScopeVersionOut,
)
from app.services.ai.base import LLMProvider
from app.services.ai.factory import get_llm_provider
from app.services.scope_generation_service import ScopeGenerationService

router = APIRouter(prefix="/api/projects", tags=["Scope"])
_scope_service = ScopeGenerationService()


@router.post("/{project_id}/scope", response_model=ScopeVersionOut)
def create_or_update_scope(
    project_id: str,
    payload: Optional[ScopeCreateOrUpdateRequest] = Body(default=None),
    current_user: dict = Depends(get_current_user),
    repo: DatabaseRepository = Depends(get_repository),
    llm: LLMProvider = Depends(get_llm_provider),
) -> ScopeVersionOut:
    with ThreadPoolExecutor(max_workers=4) as pool:
        f_proj = pool.submit(repo.get_project_for_user, project_id, current_user["id"])
        f_reqs = pool.submit(repo.list_requirements_for_project, project_id, current_user["id"])
        f_qs = pool.submit(repo.list_questions_for_project, project_id, current_user["id"])
        f_brief = pool.submit(repo.get_latest_brief_version, project_id, current_user["id"])

        project = f_proj.result()
        if not project:
            raise NotFoundError("Project not found.")

        reqs = f_reqs.result()
        questions = f_qs.result()
        latest_brief = f_brief.result()

    req_body = payload or ScopeCreateOrUpdateRequest()

    if req_body.content is not None:
        scope_content = req_body.content
        # Preserve deterministic separation: AI suggestions always remain marked as requiring separate approval
        scope_content.additional_requirements = [
            AdditionalRequirementSuggestion(
                title=s.title,
                description=s.description,
                impact_note=s.impact_note,
                requires_separate_approval=True,
                ai_suggested=s.ai_suggested,
            )
            for s in scope_content.additional_requirements
        ]
        # Always refresh unresolved warnings deterministically
        approved_reqs = [
            r
            for r in reqs
            if r.get("status") == "CONFIRMED" and r.get("human_review_status") == "APPROVED"
        ]
        scope_content.unresolved_warnings = _scope_service.build_unresolved_warnings(
            reqs, questions, approved_reqs
        )
    else:
        use_llm = (
            llm
            if (req_body.regenerate or not repo.get_latest_scope_version(project_id, current_user["id"]))
            else None
        )
        scope_content = _scope_service.generate_scope(
            project, reqs, questions, latest_brief=latest_brief, llm=use_llm
        )

    approval_status = (
        ScopeApprovalStatus.APPROVED if req_body.approve else ScopeApprovalStatus.DRAFT
    )
    approved_at = datetime.now(timezone.utc).isoformat() if req_body.approve else None

    version = repo.create_scope_version(
        project_id=project_id,
        user_id=current_user["id"],
        approval_status=approval_status.value,
        content=scope_content.model_dump(),
        decision_note=req_body.decision_note,
        approved_at=approved_at,
    )

    if req_body.approve:
        repo.create_decision(
            project_id=project_id,
            user_id=current_user["id"],
            action="SCOPE_APPROVED",
            new_value=f"scope-v{version['version_number']}",
            note=req_body.decision_note,
        )

    repo.create_audit_log(
        user_id=current_user["id"],
        project_id=project_id,
        event_type="SCOPE_APPROVED" if req_body.approve else "SCOPE_VERSION_CREATED",
        summary=f"Created project scope v{version['version_number']} ({approval_status.value}).",
    )
    return ScopeVersionOut(**version)


@router.get("/{project_id}/scope", response_model=ScopeVersionOut)
def get_latest_scope(
    project_id: str,
    current_user: dict = Depends(get_current_user),
    repo: DatabaseRepository = Depends(get_repository),
) -> ScopeVersionOut:
    project = repo.get_project_for_user(project_id, current_user["id"])
    if not project:
        raise NotFoundError("Project not found.")
    latest = repo.get_latest_scope_version(project_id, current_user["id"])
    if not latest:
        raise NotFoundError("No project scope has been generated for this project yet.")
    return ScopeVersionOut(**latest)


@router.get("/{project_id}/scopes", response_model=List[ScopeVersionOut])
def list_scope_versions(
    project_id: str,
    current_user: dict = Depends(get_current_user),
    repo: DatabaseRepository = Depends(get_repository),
) -> List[ScopeVersionOut]:
    project = repo.get_project_for_user(project_id, current_user["id"])
    if not project:
        raise NotFoundError("Project not found.")
    versions = repo.list_scope_versions_for_project(project_id, current_user["id"])
    return [ScopeVersionOut(**v) for v in versions]
