import re
from typing import Optional

from fastapi import APIRouter, Depends, Query
from fastapi.responses import Response

from app.core.errors import NotFoundError
from app.core.security import get_current_user
from app.db.base import DatabaseRepository
from app.db.factory import get_repository
from app.services.export_service import ExportService

router = APIRouter(prefix="/api/projects", tags=["Export"])
_exporter = ExportService()


def _safe_slug(title: str) -> str:
    slug = re.sub(r"[^a-zA-Z0-9]+", "-", title.lower()).strip("-")
    return slug[:40] or "project"


def _resolve_brief_version(
    repo: DatabaseRepository, project_id: str, user_id: str, version: Optional[int]
) -> dict:
    if version is not None:
        versions = repo.list_brief_versions_for_project(project_id, user_id)
        for v in versions:
            if v["version_number"] == version:
                return v
        raise NotFoundError(f"Brief version v{version} not found.")
    latest = repo.get_latest_brief_version(project_id, user_id)
    if not latest:
        raise NotFoundError("No brief version exists to export. Generate a brief first.")
    return latest


@router.get("/{project_id}/export/pdf")
def export_pdf(
    project_id: str,
    version: Optional[int] = Query(default=None, ge=1),
    current_user: dict = Depends(get_current_user),
    repo: DatabaseRepository = Depends(get_repository),
) -> Response:
    project = repo.get_project_for_user(project_id, current_user["id"])
    if not project:
        raise NotFoundError("Project not found.")
    brief_version = _resolve_brief_version(repo, project_id, current_user["id"], version)
    pdf_bytes = _exporter.render_pdf(project, brief_version)
    filename = f"briefready-{_safe_slug(project['title'])}-v{brief_version['version_number']}.pdf"
    repo.create_audit_log(
        user_id=current_user["id"],
        project_id=project_id,
        event_type="BRIEF_EXPORTED_PDF",
        summary=f"Exported brief v{brief_version['version_number']} as PDF.",
    )
    return Response(
        content=pdf_bytes,
        media_type="application/pdf",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )


@router.get("/{project_id}/export/docx")
def export_docx(
    project_id: str,
    version: Optional[int] = Query(default=None, ge=1),
    current_user: dict = Depends(get_current_user),
    repo: DatabaseRepository = Depends(get_repository),
) -> Response:
    project = repo.get_project_for_user(project_id, current_user["id"])
    if not project:
        raise NotFoundError("Project not found.")
    brief_version = _resolve_brief_version(repo, project_id, current_user["id"], version)
    docx_bytes = _exporter.render_docx(project, brief_version)
    filename = f"briefready-{_safe_slug(project['title'])}-v{brief_version['version_number']}.docx"
    repo.create_audit_log(
        user_id=current_user["id"],
        project_id=project_id,
        event_type="BRIEF_EXPORTED_DOCX",
        summary=f"Exported brief v{brief_version['version_number']} as DOCX.",
    )
    return Response(
        content=docx_bytes,
        media_type="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )
