from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from typing import List, Optional

from fastapi import APIRouter, Depends, Query

from app.core.errors import NotFoundError
from app.core.security import get_current_user
from app.db.base import DatabaseRepository
from app.db.factory import get_repository
from app.models.schemas import (
    ChangeImpactAnalyzeRequest,
    ChangeImpactRecordOut,
    ChangeImpactSummary,
    ReviewerCommentCreateRequest,
    ReviewerCommentOut,
    ReviewerCommentUpdateRequest,
    VersionCompareOut,
)
from app.services.ai.factory import get_llm_provider
from app.services.registry import get_change_impact_service, get_version_comparison_service

router = APIRouter(tags=["Version Comparison, Comments & Impact"])


@router.get("/api/projects/{project_id}/compare", response_model=VersionCompareOut)
def compare_project_versions(
    project_id: str,
    from_req_version: Optional[int] = Query(default=None, ge=1),
    to_req_version: Optional[int] = Query(default=None, ge=1),
    current_user: dict = Depends(get_current_user),
    repo: DatabaseRepository = Depends(get_repository),
) -> VersionCompareOut:
    with ThreadPoolExecutor(max_workers=5) as pool:
        f_proj = pool.submit(repo.get_project_for_user, project_id, current_user["id"])
        f_reqs = pool.submit(repo.list_requirements_for_project, project_id, current_user["id"])
        f_rvers = pool.submit(repo.list_requirement_versions_for_project, project_id, current_user["id"])
        f_briefs = pool.submit(repo.list_brief_versions_for_project, project_id, current_user["id"])
        f_scopes = pool.submit(repo.list_scope_versions_for_project, project_id, current_user["id"])
        f_props = pool.submit(repo.list_proposal_versions_for_project, project_id, current_user["id"])

        project = f_proj.result()
        if not project:
            raise NotFoundError("Project not found.")
        reqs = f_reqs.result()
        rvers = f_rvers.result()
        briefs = f_briefs.result()
        scopes = f_scopes.result()
        props = f_props.result()

    return get_version_comparison_service().compare_project_versions(
        project_id=project_id,
        current_requirements=reqs,
        req_versions=rvers,
        brief_versions=briefs,
        scope_versions=scopes,
        proposal_versions=props,
        from_req_version=from_req_version,
        to_req_version=to_req_version,
    )


@router.post("/api/projects/{project_id}/comments", response_model=ReviewerCommentOut)
def create_reviewer_comment(
    project_id: str,
    payload: ReviewerCommentCreateRequest,
    current_user: dict = Depends(get_current_user),
    repo: DatabaseRepository = Depends(get_repository),
) -> ReviewerCommentOut:
    project = repo.get_project_for_user(project_id, current_user["id"])
    if not project:
        raise NotFoundError("Project not found.")
    req = repo.get_requirement_for_user(payload.requirement_id, current_user["id"])
    if not req or req["project_id"] != project_id:
        raise NotFoundError("Requirement not found.")

    author = current_user.get("full_name") or current_user.get("email") or "Reviewer"
    created = repo.create_reviewer_comment(
        project_id=project_id,
        requirement_id=payload.requirement_id,
        user_id=current_user["id"],
        author_name=author,
        comment_text=payload.comment_text.strip(),
        source_quote=(payload.source_quote.strip() if payload.source_quote else req.get("source_evidence")),
    )
    repo.create_audit_log(
        user_id=current_user["id"],
        project_id=project_id,
        event_type="REVIEWER_COMMENT_ADDED",
        summary=f"Reviewer {author} commented on requirement {req['code']}.",
        metadata={"requirement_id": req["id"], "comment_id": created["id"]},
    )
    return ReviewerCommentOut(**created)


@router.get("/api/projects/{project_id}/comments", response_model=List[ReviewerCommentOut])
def list_reviewer_comments(
    project_id: str,
    current_user: dict = Depends(get_current_user),
    repo: DatabaseRepository = Depends(get_repository),
) -> List[ReviewerCommentOut]:
    project = repo.get_project_for_user(project_id, current_user["id"])
    if not project:
        raise NotFoundError("Project not found.")
    rows = repo.list_reviewer_comments_for_project(project_id, current_user["id"])
    return [ReviewerCommentOut(**r) for r in rows]


@router.patch("/api/comments/{comment_id}", response_model=ReviewerCommentOut)
def update_reviewer_comment(
    comment_id: str,
    payload: ReviewerCommentUpdateRequest,
    current_user: dict = Depends(get_current_user),
    repo: DatabaseRepository = Depends(get_repository),
) -> ReviewerCommentOut:
    resolved_at = datetime.now(timezone.utc).isoformat() if payload.status == "RESOLVED" else None
    updated = repo.update_reviewer_comment(
        comment_id, current_user["id"], {"status": payload.status, "resolved_at": resolved_at}
    )
    if not updated:
        raise NotFoundError("Comment not found.")
    repo.create_audit_log(
        user_id=current_user["id"],
        project_id=updated["project_id"],
        event_type="REVIEWER_COMMENT_UPDATED",
        summary=f"Comment marked {payload.status}.",
        metadata={"comment_id": comment_id},
    )
    return ReviewerCommentOut(**updated)


@router.post("/api/projects/{project_id}/impact-analysis", response_model=ChangeImpactRecordOut)
def run_change_impact_analysis(
    project_id: str,
    payload: ChangeImpactAnalyzeRequest,
    current_user: dict = Depends(get_current_user),
    repo: DatabaseRepository = Depends(get_repository),
) -> ChangeImpactRecordOut:
    project = repo.get_project_for_user(project_id, current_user["id"])
    if not project:
        raise NotFoundError("Project not found.")

    reqs = repo.list_requirements_for_project(project_id, current_user["id"])
    req_versions = repo.list_requirement_versions_for_project(project_id, current_user["id"])
    latest_ver = req_versions[0]["version_number"] if req_versions else None

    llm = None
    try:
        candidate = get_llm_provider()
        if getattr(candidate, "api_key", ""):
            llm = candidate
    except Exception:
        llm = None

    summary = get_change_impact_service().analyze_impact(
        project=project,
        current_requirements=reqs,
        updated_request=payload.updated_request.strip(),
        llm=llm,
    )

    if payload.apply_to_project:
        repo.update_project(project_id, current_user["id"], {"raw_request": payload.updated_request.strip()})

    record = repo.create_change_impact_record(
        project_id=project_id,
        user_id=current_user["id"],
        from_version=latest_ver,
        to_version=(latest_ver + 1) if latest_ver else None,
        baseline_request_text=project["raw_request"],
        updated_request_text=payload.updated_request.strip(),
        summary=summary.model_dump(),
    )
    repo.create_audit_log(
        user_id=current_user["id"],
        project_id=project_id,
        event_type="CHANGE_IMPACT_ANALYZED",
        summary=(
            f"Change impact analysis: {summary.modified_count} modified, {summary.added_count} added, "
            f"{summary.removed_count} removed, {summary.dependency_ripple_count} ripple item(s)."
        ),
        metadata={"impact_record_id": record["id"]},
    )
    return ChangeImpactRecordOut(
        id=record["id"],
        project_id=record["project_id"],
        from_version=record.get("from_version"),
        to_version=record.get("to_version"),
        baseline_request_text=record["baseline_request_text"],
        updated_request_text=record["updated_request_text"],
        summary=ChangeImpactSummary(**record["summary"]),
        created_at=record["created_at"],
    )


@router.get("/api/projects/{project_id}/impact-analysis", response_model=List[ChangeImpactRecordOut])
def list_change_impact_records(
    project_id: str,
    current_user: dict = Depends(get_current_user),
    repo: DatabaseRepository = Depends(get_repository),
) -> List[ChangeImpactRecordOut]:
    project = repo.get_project_for_user(project_id, current_user["id"])
    if not project:
        raise NotFoundError("Project not found.")
    rows = repo.list_change_impact_records_for_project(project_id, current_user["id"])
    return [
        ChangeImpactRecordOut(
            id=r["id"],
            project_id=r["project_id"],
            from_version=r.get("from_version"),
            to_version=r.get("to_version"),
            baseline_request_text=r["baseline_request_text"],
            updated_request_text=r["updated_request_text"],
            summary=ChangeImpactSummary(**r["summary"]),
            created_at=r["created_at"],
        )
        for r in rows
    ]
