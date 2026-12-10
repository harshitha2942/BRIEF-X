import re
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from typing import List, Optional

from fastapi import APIRouter, Body, Depends, Query
from fastapi.responses import Response

from app.core.errors import NotFoundError
from app.core.security import get_current_user
from app.db.base import DatabaseRepository
from app.db.factory import get_repository
from app.models.schemas import (
    ProposalApprovalStatus,
    ProposalCreateOrUpdateRequest,
    ProposalVersionOut,
)
from app.services.ai.base import LLMProvider
from app.services.ai.factory import get_llm_provider
from app.services.registry import get_export_service, get_proposal_service

router = APIRouter(prefix="/api/projects", tags=["Proposal"])


def _safe_slug(title: str) -> str:
    slug = re.sub(r"[^a-zA-Z0-9]+", "-", title.lower()).strip("-")
    return slug[:40] or "project"


@router.post("/{project_id}/proposal", response_model=ProposalVersionOut)
def create_or_update_proposal(
    project_id: str,
    payload: Optional[ProposalCreateOrUpdateRequest] = Body(default=None),
    current_user: dict = Depends(get_current_user),
    repo: DatabaseRepository = Depends(get_repository),
    llm: LLMProvider = Depends(get_llm_provider),
) -> ProposalVersionOut:
    with ThreadPoolExecutor(max_workers=4) as pool:
        f_proj = pool.submit(repo.get_project_for_user, project_id, current_user["id"])
        f_reqs = pool.submit(repo.list_requirements_for_project, project_id, current_user["id"])
        f_brief = pool.submit(repo.get_latest_brief_version, project_id, current_user["id"])
        f_scope = pool.submit(repo.get_latest_scope_version, project_id, current_user["id"])

        project = f_proj.result()
        if not project:
            raise NotFoundError("Project not found.")

        reqs = f_reqs.result()
        latest_brief = f_brief.result()
        latest_scope = f_scope.result()

    req_body = payload or ProposalCreateOrUpdateRequest()

    if req_body.content is not None:
        proposal_content = req_body.content
        proposal_content.project_name = project["title"]
        if req_body.client_name is not None and req_body.client_name.strip():
            proposal_content.client_name = req_body.client_name.strip()
        elif not proposal_content.client_name.strip():
            proposal_content.client_name = "To be confirmed"
        if req_body.estimated_cost is not None and req_body.estimated_cost.strip():
            proposal_content.estimated_cost = req_body.estimated_cost.strip()
        elif not proposal_content.estimated_cost.strip():
            proposal_content.estimated_cost = "To be confirmed"
    else:
        use_llm = (
            llm
            if (req_body.regenerate or not repo.get_latest_proposal_version(project_id, current_user["id"]))
            else None
        )
        proposal_content = get_proposal_service().generate_proposal(
            project=project,
            requirements=reqs,
            latest_brief=latest_brief,
            latest_scope=latest_scope,
            client_name=req_body.client_name,
            estimated_cost=req_body.estimated_cost,
            timeline_input=req_body.timeline_input,
            llm=use_llm,
        )

    # Keep Scope approval strictly separate from Proposal approval
    scope_status = (latest_scope or {}).get("approval_status") or "UNAPPROVED"
    approval_status = (
        ProposalApprovalStatus.APPROVED if req_body.approve else ProposalApprovalStatus.DRAFT
    )
    approved_at_dt = datetime.now(timezone.utc) if req_body.approve else None
    approved_at_iso = approved_at_dt.isoformat() if approved_at_dt else None

    proposal_content.approval_section.approval_status = approval_status
    proposal_content.approval_section.scope_approval_status = scope_status
    proposal_content.approval_section.approved_at = approved_at_dt

    version = repo.create_proposal_version(
        project_id=project_id,
        user_id=current_user["id"],
        approval_status=approval_status.value,
        content=proposal_content.model_dump(mode="json"),
        scope_version_id=(latest_scope or {}).get("id"),
        decision_note=req_body.decision_note,
        approved_at=approved_at_iso,
    )

    if req_body.approve:
        repo.create_decision(
            project_id=project_id,
            user_id=current_user["id"],
            action="PROPOSAL_APPROVED",
            new_value=f"proposal-v{version['version_number']}",
            note=req_body.decision_note,
        )

    repo.create_audit_log(
        user_id=current_user["id"],
        project_id=project_id,
        event_type="PROPOSAL_APPROVED" if req_body.approve else "PROPOSAL_VERSION_CREATED",
        summary=f"Created proposal v{version['version_number']} ({approval_status.value}).",
    )
    return ProposalVersionOut(**version)


@router.get("/{project_id}/proposal", response_model=ProposalVersionOut)
def get_latest_proposal(
    project_id: str,
    current_user: dict = Depends(get_current_user),
    repo: DatabaseRepository = Depends(get_repository),
) -> ProposalVersionOut:
    project = repo.get_project_for_user(project_id, current_user["id"])
    if not project:
        raise NotFoundError("Project not found.")
    latest = repo.get_latest_proposal_version(project_id, current_user["id"])
    if not latest:
        raise NotFoundError("No proposal has been generated for this project yet.")
    return ProposalVersionOut(**latest)


@router.get("/{project_id}/proposals", response_model=List[ProposalVersionOut])
def list_proposal_versions(
    project_id: str,
    current_user: dict = Depends(get_current_user),
    repo: DatabaseRepository = Depends(get_repository),
) -> List[ProposalVersionOut]:
    project = repo.get_project_for_user(project_id, current_user["id"])
    if not project:
        raise NotFoundError("Project not found.")
    versions = repo.list_proposal_versions_for_project(project_id, current_user["id"])
    return [ProposalVersionOut(**v) for v in versions]


@router.get("/{project_id}/proposal/export/pdf")
def export_proposal_pdf(
    project_id: str,
    version: Optional[int] = Query(default=None, ge=1),
    current_user: dict = Depends(get_current_user),
    repo: DatabaseRepository = Depends(get_repository),
) -> Response:
    project = repo.get_project_for_user(project_id, current_user["id"])
    if not project:
        raise NotFoundError("Project not found.")

    if version is not None:
        versions = repo.list_proposal_versions_for_project(project_id, current_user["id"])
        prop_version = next((v for v in versions if v["version_number"] == version), None)
        if not prop_version:
            raise NotFoundError(f"Proposal version v{version} not found.")
    else:
        prop_version = repo.get_latest_proposal_version(project_id, current_user["id"])
        if not prop_version:
            raise NotFoundError("No proposal version exists to export. Generate a proposal first.")

    approvals = repo.list_client_approvals_for_project(project_id, current_user["id"])
    pdf_bytes = get_export_service().render_proposal_pdf(project, prop_version, approvals=approvals)
    filename = f"briefready-proposal-{_safe_slug(project['title'])}-v{prop_version['version_number']}.pdf"
    repo.create_audit_log(
        user_id=current_user["id"],
        project_id=project_id,
        event_type="PROPOSAL_EXPORTED_PDF",
        summary=f"Exported proposal v{prop_version['version_number']} as PDF.",
    )
    return Response(
        content=pdf_bytes,
        media_type="application/pdf",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )


@router.get("/{project_id}/proposal/export/docx")
def export_proposal_docx(
    project_id: str,
    version: Optional[int] = Query(default=None, ge=1),
    current_user: dict = Depends(get_current_user),
    repo: DatabaseRepository = Depends(get_repository),
) -> Response:
    project = repo.get_project_for_user(project_id, current_user["id"])
    if not project:
        raise NotFoundError("Project not found.")

    if version is not None:
        versions = repo.list_proposal_versions_for_project(project_id, current_user["id"])
        prop_version = next((v for v in versions if v["version_number"] == version), None)
        if not prop_version:
            raise NotFoundError(f"Proposal version v{version} not found.")
    else:
        prop_version = repo.get_latest_proposal_version(project_id, current_user["id"])
        if not prop_version:
            raise NotFoundError("No proposal version exists to export. Generate a proposal first.")

    approvals = repo.list_client_approvals_for_project(project_id, current_user["id"])
    docx_bytes = get_export_service().render_proposal_docx(project, prop_version, approvals=approvals)
    filename = f"briefready-proposal-{_safe_slug(project['title'])}-v{prop_version['version_number']}.docx"
    repo.create_audit_log(
        user_id=current_user["id"],
        project_id=project_id,
        event_type="PROPOSAL_EXPORTED_DOCX",
        summary=f"Exported proposal v{prop_version['version_number']} as DOCX.",
    )
    return Response(
        content=docx_bytes,
        media_type="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )
