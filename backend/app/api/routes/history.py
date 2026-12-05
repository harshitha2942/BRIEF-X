from concurrent.futures import ThreadPoolExecutor

from fastapi import APIRouter, Depends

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
    with ThreadPoolExecutor(max_workers=4) as pool:
        f_proj = pool.submit(repo.get_project_for_user, project_id, current_user["id"])
        f_briefs = pool.submit(repo.list_brief_versions_for_project, project_id, current_user["id"])
        f_decs = pool.submit(repo.list_decisions_for_project, project_id, current_user["id"])
        f_logs = pool.submit(repo.list_audit_logs_for_project, project_id, current_user["id"])

        project = f_proj.result()
        if not project:
            raise NotFoundError("Project not found.")

        brief_versions = f_briefs.result()
        decisions = f_decs.result()
        audit_logs = f_logs.result()

    return ProjectHistoryOut(
        project_id=project_id,
        brief_versions=[BriefVersionOut(**b) for b in brief_versions],
        decisions=[DecisionOut(**d) for d in decisions],
        audit_logs=[AuditLogOut(**a) for a in audit_logs],
    )
