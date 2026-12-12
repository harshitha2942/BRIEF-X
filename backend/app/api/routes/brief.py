from typing import Optional

from fastapi import APIRouter, Body, Depends

from app.core.concurrency import run_parallel
from app.core.errors import NotFoundError
from app.core.security import get_current_user
from app.db.base import DatabaseRepository
from app.db.factory import get_repository
from app.models.schemas import (
    BriefApprovalStatus,
    BriefCreateOrUpdateRequest,
    BriefVersionOut,
    ProjectStatus,
)
from app.services.ai.factory import get_llm_provider
from app.services.registry import get_brief_service

router = APIRouter(prefix="/api/projects", tags=["Brief"])


@router.post("/{project_id}/brief", response_model=BriefVersionOut)
def create_or_update_brief(
    project_id: str,
    payload: Optional[BriefCreateOrUpdateRequest] = Body(default=None),
    current_user: dict = Depends(get_current_user),
    repo: DatabaseRepository = Depends(get_repository),
) -> BriefVersionOut:
    project = repo.get_project_for_user(project_id, current_user["id"])
    if not project:
        raise NotFoundError("Project not found.")

    reqs = repo.list_requirements_for_project(project_id, current_user["id"])
    questions = repo.list_questions_for_project(project_id, current_user["id"])

    req_body = payload or BriefCreateOrUpdateRequest()

    if req_body.content is not None:
        brief_content = req_body.content
    else:
        llm = None
        if req_body.regenerate or not repo.get_latest_brief_version(project_id, current_user["id"]):
            try:
                llm = get_llm_provider()
            except Exception:
                llm = None
        brief_content = get_brief_service().generate_brief(project, reqs, questions, llm=llm)

    # Integrity rule: never silently drop unresolved open questions when approving
    open_qs = [
        f"[{q.get('priority', 'MEDIUM')}] {q['question_text']}"
        for q in questions
        if q.get("status") == "OPEN"
    ]
    if open_qs and not brief_content.unresolved_questions:
        brief_content.unresolved_questions = open_qs

    approval_status = (
        BriefApprovalStatus.APPROVED if req_body.approve else BriefApprovalStatus.DRAFT
    )
    brief_content.approval_status = approval_status

    version = repo.create_brief_version(
        project_id=project_id,
        user_id=current_user["id"],
        approval_status=approval_status.value,
        content=brief_content.model_dump(),
        decision_note=req_body.decision_note,
    )

    if req_body.approve:
        repo.update_project(
            project_id,
            current_user["id"],
            {"status": ProjectStatus.BRIEF_APPROVED.value},
        )
        repo.create_decision(
            project_id=project_id,
            user_id=current_user["id"],
            action="BRIEF_APPROVED",
            new_value=f"v{version['version_number']}",
            note=req_body.decision_note,
        )

    repo.create_audit_log(
        user_id=current_user["id"],
        project_id=project_id,
        event_type="BRIEF_APPROVED" if req_body.approve else "BRIEF_VERSION_CREATED",
        summary=f"Created brief v{version['version_number']} ({approval_status.value}).",
    )
    return BriefVersionOut(**version)


@router.get("/{project_id}/brief", response_model=BriefVersionOut)
def get_latest_brief(
    project_id: str,
    current_user: dict = Depends(get_current_user),
    repo: DatabaseRepository = Depends(get_repository),
) -> BriefVersionOut:
    project, latest = run_parallel(
        lambda: repo.get_project_for_user(project_id, current_user["id"]),
        lambda: repo.get_latest_brief_version(project_id, current_user["id"]),
    )
    if not project:
        raise NotFoundError("Project not found.")
    if not latest:
        raise NotFoundError("No brief has been generated for this project yet.")
    return BriefVersionOut(**latest)
