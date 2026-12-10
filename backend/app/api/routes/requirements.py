from typing import List, Optional

from fastapi import APIRouter, Depends, Query

from app.core.errors import NotFoundError
from app.core.security import get_current_user
from app.db.base import DatabaseRepository
from app.db.factory import get_repository
from app.models.schemas import RequirementOut, RequirementStatus, RequirementUpdateRequest
from app.services.registry import get_validation_service

router = APIRouter(tags=["Requirements"])


@router.get("/api/projects/{project_id}/requirements", response_model=List[RequirementOut])
def list_requirements(
    project_id: str,
    status_filter: Optional[RequirementStatus] = Query(default=None, alias="status"),
    search: Optional[str] = Query(default=None),
    current_user: dict = Depends(get_current_user),
    repo: DatabaseRepository = Depends(get_repository),
) -> List[RequirementOut]:
    project = repo.get_project_for_user(project_id, current_user["id"])
    if not project:
        raise NotFoundError("Project not found.")
    reqs = repo.list_requirements_for_project(project_id, current_user["id"])
    if status_filter:
        reqs = [r for r in reqs if r["status"] == status_filter.value]
    if search and search.strip():
        needle = search.strip().lower()
        reqs = [
            r
            for r in reqs
            if needle in r["title"].lower()
            or needle in r["description"].lower()
            or needle in r["code"].lower()
            or needle in (r.get("source_evidence") or "").lower()
        ]
    return [RequirementOut(**r) for r in reqs]


@router.patch("/api/requirements/{requirement_id}", response_model=RequirementOut)
def update_requirement(
    requirement_id: str,
    payload: RequirementUpdateRequest,
    current_user: dict = Depends(get_current_user),
    repo: DatabaseRepository = Depends(get_repository),
) -> RequirementOut:
    existing = repo.get_requirement_for_user(requirement_id, current_user["id"])
    if not existing:
        raise NotFoundError("Requirement not found.")

    updates: dict = {}
    if payload.title is not None:
        updates["title"] = payload.title.strip()
    if payload.description is not None:
        updates["description"] = payload.description.strip()
    if payload.status is not None:
        updates["status"] = payload.status.value
    if payload.human_review_status is not None:
        updates["human_review_status"] = payload.human_review_status.value
        if payload.human_review_status.value == "APPROVED":
            updates["needs_human_review"] = False

    updated = repo.update_requirement(requirement_id, current_user["id"], updates)
    if not updated:
        raise NotFoundError("Requirement not found.")

    # Record human decision
    repo.create_decision(
        project_id=existing["project_id"],
        requirement_id=requirement_id,
        user_id=current_user["id"],
        action="REQUIREMENT_REVIEWED",
        previous_value=f"{existing['status']} ({existing['human_review_status']})",
        new_value=f"{updated['status']} ({updated['human_review_status']})",
        note=payload.decision_note,
    )

    # Recompute completeness score deterministically and snapshot requirement version
    project = repo.get_project_for_user(existing["project_id"], current_user["id"])
    if project:
        all_reqs = repo.list_requirements_for_project(project["id"], current_user["id"])
        all_qs = repo.list_questions_for_project(project["id"], current_user["id"])
        completeness = get_validation_service().calculate_completeness(all_reqs, all_qs)
        repo.update_project(
            project["id"],
            current_user["id"],
            {
                "completeness_score": completeness.score,
                "completeness_breakdown": completeness.model_dump(),
            },
        )
        repo.create_requirement_version(
            project_id=project["id"],
            user_id=current_user["id"],
            trigger_event="HUMAN_EDIT",
            requirements_snapshot=all_reqs,
        )

    repo.create_audit_log(
        user_id=current_user["id"],
        project_id=existing["project_id"],
        event_type="REQUIREMENT_UPDATED",
        summary=f"Updated requirement {existing['code']} -> {updated['status']} ({updated['human_review_status']}).",
    )
    return RequirementOut(**updated)
