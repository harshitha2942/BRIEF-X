from datetime import datetime, timedelta, timezone
from typing import Any, Dict, List

from fastapi import APIRouter, BackgroundTasks, Depends, Request

from app.core.concurrency import run_parallel
from app.core.config import get_settings
from app.core.errors import NotFoundError
from app.core.rate_limit import enforce_rate_limit
from app.core.security import get_current_user
from app.db.base import DatabaseRepository
from app.db.factory import get_repository
from app.models.schemas import (
    ClientApprovalOut,
    ClientResponseOut,
    ClientResponseReviewRequest,
    PortalApprovalSubmitRequest,
    PortalClarificationSubmitRequest,
    PortalSubmitResultOut,
    PublicPortalViewOut,
    ShareLinkCreatedOut,
    ShareLinkCreateRequest,
    ShareLinkOut,
)
from app.services.registry import get_collaboration_service, get_notification_service

router = APIRouter(tags=["Client Collaboration Portal"])


def _safe_notify_owner(
    repo: DatabaseRepository,
    project: Dict[str, Any],
    user_id: str,
    event_type: str,
    portal_url: str,
    custom_message: str | None,
    dedup_key: str,
) -> None:
    try:
        get_notification_service().send_notifications(
            repo=repo,
            project=project,
            user_id=user_id,
            event_type=event_type,
            channels=["EMAIL"],
            portal_url=portal_url,
            custom_message=custom_message,
            dedup_key=dedup_key,
        )
    except Exception:
        pass


def _client_ip(request: Request) -> str:
    forwarded = request.headers.get("x-forwarded-for")
    if forwarded:
        return forwarded.split(",")[0].strip()
    return request.client.host if request.client else "unknown"


def _is_link_active(link: Dict[str, Any]) -> bool:
    if link.get("revoked_at"):
        return False
    exp = datetime.fromisoformat(str(link["expires_at"]).replace("Z", "+00:00"))
    if exp.tzinfo is None:
        exp = exp.replace(tzinfo=timezone.utc)
    return exp > datetime.now(timezone.utc)


def _to_share_link_out(link: Dict[str, Any]) -> ShareLinkOut:
    return ShareLinkOut(
        id=link["id"],
        project_id=link["project_id"],
        token_prefix=link.get("token_prefix", ""),
        client_name=link.get("client_name", ""),
        client_email=link.get("client_email"),
        client_phone=link.get("client_phone"),
        preferred_language=link.get("preferred_language", "en"),
        expires_at=link["expires_at"],
        revoked_at=link.get("revoked_at"),
        last_accessed_at=link.get("last_accessed_at"),
        access_count=int(link.get("access_count", 0)),
        is_active=_is_link_active(link),
        created_at=link["created_at"],
    )


@router.post("/api/projects/{project_id}/share-links", response_model=ShareLinkCreatedOut)
def create_share_link(
    project_id: str,
    payload: ShareLinkCreateRequest,
    request: Request,
    current_user: dict = Depends(get_current_user),
    repo: DatabaseRepository = Depends(get_repository),
) -> ShareLinkCreatedOut:
    project = repo.get_project_for_user(project_id, current_user["id"])
    if not project:
        raise NotFoundError("Project not found.")

    collab = get_collaboration_service()
    raw_token, token_hash, token_prefix = collab.generate_share_token()
    expires_at = (datetime.now(timezone.utc) + timedelta(hours=payload.expires_in_hours)).isoformat()

    created = repo.create_share_link(
        project_id=project_id,
        user_id=current_user["id"],
        token_hash=token_hash,
        token_prefix=token_prefix,
        client_name=payload.client_name.strip(),
        expires_at=expires_at,
        client_email=payload.client_email.strip() if payload.client_email else None,
        client_phone=payload.client_phone.strip() if payload.client_phone else None,
        preferred_language=payload.preferred_language.strip().lower(),
    )

    # Save contact metadata to notification preferences if supplied
    if payload.client_email or payload.client_phone:
        pref_updates: Dict[str, Any] = {}
        if payload.client_email:
            pref_updates["client_email"] = payload.client_email.strip()
        if payload.client_phone:
            pref_updates["client_whatsapp"] = payload.client_phone.strip()
        repo.upsert_notification_preferences(project_id, current_user["id"], pref_updates)

    repo.create_audit_log(
        user_id=current_user["id"],
        project_id=project_id,
        event_type="SHARE_LINK_CREATED",
        summary=(
            f"Created client share link ({token_prefix}...) for '{payload.client_name or 'Client'}' "
            f"expiring in {payload.expires_in_hours}h."
        ),
        metadata={"share_link_id": created["id"], "expires_at": expires_at},
    )

    portal_url = collab.build_portal_url(raw_token, request_origin=request.headers.get("origin"))
    out = _to_share_link_out(created)
    return ShareLinkCreatedOut(**out.model_dump(), share_token=raw_token, portal_url=portal_url)


@router.get("/api/projects/{project_id}/share-links", response_model=List[ShareLinkOut])
def list_share_links(
    project_id: str,
    current_user: dict = Depends(get_current_user),
    repo: DatabaseRepository = Depends(get_repository),
) -> List[ShareLinkOut]:
    project = repo.get_project_for_user(project_id, current_user["id"])
    if not project:
        raise NotFoundError("Project not found.")
    links = repo.list_share_links_for_project(project_id, current_user["id"])
    return [_to_share_link_out(lk) for lk in links]


@router.get("/api/projects/{project_id}/client-activity")
def get_client_activity(
    project_id: str,
    current_user: dict = Depends(get_current_user),
    repo: DatabaseRepository = Depends(get_repository),
) -> Dict[str, Any]:
    project, links, responses, approvals = run_parallel(
        lambda: repo.get_project_for_user(project_id, current_user["id"]),
        lambda: repo.list_share_links_for_project(project_id, current_user["id"]),
        lambda: repo.list_client_responses_for_project(project_id, current_user["id"]),
        lambda: repo.list_client_approvals_for_project(project_id, current_user["id"]),
    )
    if not project:
        raise NotFoundError("Project not found.")
    return {
        "share_links": [_to_share_link_out(lk).model_dump() for lk in links],
        "responses": [ClientResponseOut(**r).model_dump() for r in responses],
        "approvals": [ClientApprovalOut(**a).model_dump() for a in approvals],
    }


@router.post("/api/share-links/{link_id}/revoke", response_model=ShareLinkOut)
def revoke_share_link(
    link_id: str,
    current_user: dict = Depends(get_current_user),
    repo: DatabaseRepository = Depends(get_repository),
) -> ShareLinkOut:
    link = repo.get_share_link_by_id(link_id, current_user["id"])
    if not link:
        raise NotFoundError("Share link not found.")
    revoked_at = datetime.now(timezone.utc).isoformat()
    updated = repo.update_share_link(link_id, {"revoked_at": revoked_at}) or {
        **link,
        "revoked_at": revoked_at,
    }
    repo.create_audit_log(
        user_id=current_user["id"],
        project_id=link["project_id"],
        event_type="SHARE_LINK_REVOKED",
        summary=f"Revoked client share link ({link.get('token_prefix', '')}...).",
        metadata={"share_link_id": link_id},
    )
    return _to_share_link_out(updated)


@router.post("/api/client-responses/{response_id}/review", response_model=ClientResponseOut)
def review_client_response(
    response_id: str,
    payload: ClientResponseReviewRequest,
    current_user: dict = Depends(get_current_user),
    repo: DatabaseRepository = Depends(get_repository),
) -> ClientResponseOut:
    updated = repo.update_client_response(
        response_id, current_user["id"], {"review_status": payload.review_status}
    )
    if not updated:
        raise NotFoundError("Client response not found.")
    if updated.get("requirement_id"):
        req = repo.get_requirement_for_user(updated["requirement_id"], current_user["id"])
        if req:
            new_review = "APPROVED" if payload.review_status == "ACCEPTED" else "REJECTED"
            repo.update_requirement(
                req["id"],
                current_user["id"],
                {"human_review_status": new_review, "needs_human_review": False},
            )
    repo.create_audit_log(
        user_id=current_user["id"],
        project_id=updated["project_id"],
        event_type="CLIENT_RESPONSE_REVIEWED",
        summary=f"Owner marked client response as {payload.review_status}.",
        metadata={"response_id": response_id, "decision_note": payload.decision_note},
    )
    return ClientResponseOut(**updated)


# --- Public Tokenized Client Portal Endpoints (No Login Required) ---
@router.get("/api/portal/{token}", response_model=PublicPortalViewOut)
def get_public_portal(
    token: str,
    request: Request,
    repo: DatabaseRepository = Depends(get_repository),
) -> PublicPortalViewOut:
    settings = get_settings()
    enforce_rate_limit(
        f"portal_get:{_client_ip(request)}",
        max_requests=settings.portal_rate_limit_per_minute,
        window_seconds=60,
    )
    collab = get_collaboration_service()
    link = collab.validate_share_token(repo, token, record_access=True)
    return collab.build_public_portal_view(repo, link)


@router.post("/api/portal/{token}/clarifications", response_model=PortalSubmitResultOut)
def submit_portal_clarifications(
    token: str,
    payload: PortalClarificationSubmitRequest,
    request: Request,
    background_tasks: BackgroundTasks,
    repo: DatabaseRepository = Depends(get_repository),
) -> PortalSubmitResultOut:
    settings = get_settings()
    enforce_rate_limit(
        f"portal_post:{_client_ip(request)}",
        max_requests=max(10, settings.portal_rate_limit_per_minute // 2),
        window_seconds=60,
    )
    collab = get_collaboration_service()
    link = collab.validate_share_token(repo, token, record_access=False)
    result = collab.submit_client_clarifications(repo, link, payload)

    project = repo.get_project_for_user(link["project_id"], link["user_id"])
    if project:
        portal_url = collab.build_portal_url(token, request_origin=request.headers.get("origin"))
        background_tasks.add_task(
            _safe_notify_owner,
            repo,
            project,
            link["user_id"],
            "CLIENT_RESPONSE_NOTIFICATION",
            portal_url,
            None,
            f"client_resp:{link['id']}:{len(payload.answers)}",
        )
    return result


@router.post("/api/portal/{token}/approvals", response_model=PublicPortalViewOut)
def submit_portal_approval(
    token: str,
    payload: PortalApprovalSubmitRequest,
    request: Request,
    background_tasks: BackgroundTasks,
    repo: DatabaseRepository = Depends(get_repository),
) -> PublicPortalViewOut:
    settings = get_settings()
    enforce_rate_limit(
        f"portal_post:{_client_ip(request)}",
        max_requests=max(10, settings.portal_rate_limit_per_minute // 2),
        window_seconds=60,
    )
    collab = get_collaboration_service()
    link = collab.validate_share_token(repo, token, record_access=False)
    view = collab.submit_client_approval(repo, link, payload)

    project = repo.get_project_for_user(link["project_id"], link["user_id"])
    if project:
        portal_url = collab.build_portal_url(token, request_origin=request.headers.get("origin"))
        background_tasks.add_task(
            _safe_notify_owner,
            repo,
            project,
            link["user_id"],
            "CLIENT_RESPONSE_NOTIFICATION",
            portal_url,
            f"Client {payload.decision.lower()} {payload.artifact_type}.",
            f"client_approval:{link['id']}:{payload.artifact_type}:{payload.decision}",
        )
    return view
