from fastapi import APIRouter, Depends

from app.core.concurrency import run_parallel
from app.core.errors import NotFoundError
from app.core.security import get_current_user
from app.db.base import DatabaseRepository
from app.db.factory import get_repository
from app.models.schemas import (
    AuditLogOut,
    BriefVersionOut,
    DecisionOut,
    ProjectHistoryOut,
)

router = APIRouter(prefix="/api/projects", tags=["History"])


@router.get("/{project_id}/history", response_model=ProjectHistoryOut)
def get_project_history(
    project_id: str,
    current_user: dict = Depends(get_current_user),
    repo: DatabaseRepository = Depends(get_repository),
) -> ProjectHistoryOut:
    project, brief_versions, decisions, audit_logs = run_parallel(
        lambda: repo.get_project_for_user(project_id, current_user["id"]),
        lambda: repo.list_brief_versions_for_project(project_id, current_user["id"]),
        lambda: repo.list_decisions_for_project(project_id, current_user["id"]),
        lambda: repo.list_audit_logs_for_project(project_id, current_user["id"]),
    )
    if not project:
        raise NotFoundError("Project not found.")

    return ProjectHistoryOut(
        project_id=project_id,
        brief_versions=[BriefVersionOut(**b) for b in brief_versions],
        decisions=[DecisionOut(**d) for d in decisions],
        audit_logs=[AuditLogOut(**a) for a in audit_logs],
    )
