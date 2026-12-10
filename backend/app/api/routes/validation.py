from fastapi import APIRouter, Depends

from app.core.errors import NotFoundError
from app.core.security import get_current_user
from app.db.base import DatabaseRepository
from app.db.factory import get_repository
from app.models.schemas import ProjectStatus, ValidationResultOut
from app.services.registry import get_validation_service

router = APIRouter(prefix="/api/projects", tags=["Validation"])


@router.post("/{project_id}/validate", response_model=ValidationResultOut)
def validate_project(
    project_id: str,
    current_user: dict = Depends(get_current_user),
    repo: DatabaseRepository = Depends(get_repository),
) -> ValidationResultOut:
    project = repo.get_project_for_user(project_id, current_user["id"])
    if not project:
        raise NotFoundError("Project not found.")

    reqs = repo.list_requirements_for_project(project_id, current_user["id"])
    questions = repo.list_questions_for_project(project_id, current_user["id"])

    updated_reqs, updated_qs, result = get_validation_service().validate_project(project, reqs, questions)

    for r in updated_reqs:
        repo.update_requirement(
            r["id"],
            current_user["id"],
            {
                "status": r["status"],
                "description": r["description"],
                "source_evidence": r.get("source_evidence"),
                "source_span": r.get("source_span"),
                "classification_reason": r["classification_reason"],
                "confidence_score": r["confidence_score"],
                "is_inferred": r.get("is_inferred", False),
                "needs_human_review": r.get("needs_human_review", False),
                "validation_flags": r.get("validation_flags", []),
            },
        )

    for q in updated_qs:
        repo.update_question(
            q["id"],
            current_user["id"],
            {"status": q["status"]},
        )

    open_qs = sum(1 for q in updated_qs if q.get("status") == "OPEN")
    new_project_status = (
        ProjectStatus.VALIDATED.value
        if open_qs == 0 and result.passed
        else ProjectStatus.NEEDS_CLARIFICATION.value
    )
    if project.get("status") == ProjectStatus.BRIEF_APPROVED.value:
        new_project_status = ProjectStatus.BRIEF_APPROVED.value

    repo.update_project(
        project_id,
        current_user["id"],
        {
            "status": new_project_status,
            "completeness_score": result.completeness.score,
            "completeness_breakdown": result.completeness.model_dump(),
        },
    )
    if result.updated_requirements_count > 0:
        refreshed_reqs = repo.list_requirements_for_project(project_id, current_user["id"])
        repo.create_requirement_version(
            project_id=project_id,
            user_id=current_user["id"],
            trigger_event="VALIDATION_RUN",
            requirements_snapshot=refreshed_reqs,
        )
    repo.create_audit_log(
        user_id=current_user["id"],
        project_id=project_id,
        event_type="VALIDATION_RUN",
        summary=(
            f"Validation ran: {result.updated_requirements_count} requirement(s) updated, "
            f"{len(result.findings)} finding(s), completeness {result.completeness.score}%."
        ),
    )
    return result
