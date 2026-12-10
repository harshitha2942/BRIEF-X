from datetime import datetime, timezone
from typing import Optional

from fastapi import APIRouter, Depends, Header, Query, Request
from fastapi.responses import PlainTextResponse

from app.core.config import get_settings
from app.core.errors import AuthenticationError, NotFoundError
from app.core.security import get_current_user
from app.db.base import DatabaseRepository
from app.db.factory import get_repository
from app.models.schemas import (
    CommunicationLogOut,
    NotificationDispatchSummaryOut,
    NotificationPreferenceOut,
    NotificationPreferenceUpdateRequest,
    NotificationSendRequest,
)
from app.services.registry import get_notification_service

router = APIRouter(tags=["Notifications & Communications"])


def _to_pref_out(project_id: str, pref: Optional[dict]) -> NotificationPreferenceOut:
    settings = get_settings()
    p = pref or {}
    return NotificationPreferenceOut(
        project_id=project_id,
        client_email=p.get("client_email"),
        client_whatsapp=p.get("client_whatsapp"),
        email_enabled=bool(p.get("email_enabled", True)),
        whatsapp_enabled=bool(p.get("whatsapp_enabled", False)),
        whatsapp_consent=bool(p.get("whatsapp_consent", False)),
        reminder_hours=int(p.get("reminder_hours", 24)),
        last_reminded_at=p.get("last_reminded_at"),
        email_provider_configured=settings.email_configured,
        whatsapp_provider_configured=settings.whatsapp_configured,
    )


@router.get(
    "/api/projects/{project_id}/notifications/preferences",
    response_model=NotificationPreferenceOut,
)
def get_notification_preferences(
    project_id: str,
    current_user: dict = Depends(get_current_user),
    repo: DatabaseRepository = Depends(get_repository),
) -> NotificationPreferenceOut:
    project = repo.get_project_for_user(project_id, current_user["id"])
    if not project:
        raise NotFoundError("Project not found.")
    pref = repo.get_notification_preferences(project_id, current_user["id"])
    return _to_pref_out(project_id, pref)


@router.put(
    "/api/projects/{project_id}/notifications/preferences",
    response_model=NotificationPreferenceOut,
)
def update_notification_preferences(
    project_id: str,
    payload: NotificationPreferenceUpdateRequest,
    current_user: dict = Depends(get_current_user),
    repo: DatabaseRepository = Depends(get_repository),
) -> NotificationPreferenceOut:
    project = repo.get_project_for_user(project_id, current_user["id"])
    if not project:
        raise NotFoundError("Project not found.")
    saved = repo.upsert_notification_preferences(
        project_id,
        current_user["id"],
        payload.model_dump(),
    )
    repo.create_audit_log(
        user_id=current_user["id"],
        project_id=project_id,
        event_type="NOTIFICATION_PREFERENCES_UPDATED",
        summary="Updated Email/WhatsApp notification preferences and consent settings.",
    )
    return _to_pref_out(project_id, saved)


@router.get(
    "/api/projects/{project_id}/notifications/logs",
    response_model=NotificationDispatchSummaryOut,
)
def list_communication_logs(
    project_id: str,
    current_user: dict = Depends(get_current_user),
    repo: DatabaseRepository = Depends(get_repository),
) -> NotificationDispatchSummaryOut:
    project = repo.get_project_for_user(project_id, current_user["id"])
    if not project:
        raise NotFoundError("Project not found.")
    settings = get_settings()
    logs = repo.list_communication_logs_for_project(project_id, current_user["id"])
    return NotificationDispatchSummaryOut(
        email_provider_configured=settings.email_configured,
        whatsapp_provider_configured=settings.whatsapp_configured,
        logs=[CommunicationLogOut(**row) for row in logs],
    )


@router.post(
    "/api/projects/{project_id}/notifications/send",
    response_model=NotificationDispatchSummaryOut,
)
def send_project_notifications(
    project_id: str,
    payload: NotificationSendRequest,
    current_user: dict = Depends(get_current_user),
    repo: DatabaseRepository = Depends(get_repository),
) -> NotificationDispatchSummaryOut:
    project = repo.get_project_for_user(project_id, current_user["id"])
    if not project:
        raise NotFoundError("Project not found.")
    settings = get_settings()
    logs = get_notification_service().send_notifications(
        repo=repo,
        project=project,
        user_id=current_user["id"],
        event_type=payload.event_type,
        channels=payload.channels,
        portal_url=settings.frontend_base_url,
        custom_message=payload.custom_message,
        dedup_key=f"manual:{project_id}:{payload.event_type}",
    )
    return NotificationDispatchSummaryOut(
        email_provider_configured=settings.email_configured,
        whatsapp_provider_configured=settings.whatsapp_configured,
        logs=[CommunicationLogOut(**row) for row in logs],
    )


@router.post(
    "/api/projects/{project_id}/notifications/remind",
    response_model=NotificationDispatchSummaryOut,
)
def send_pending_reminder(
    project_id: str,
    current_user: dict = Depends(get_current_user),
    repo: DatabaseRepository = Depends(get_repository),
) -> NotificationDispatchSummaryOut:
    project = repo.get_project_for_user(project_id, current_user["id"])
    if not project:
        raise NotFoundError("Project not found.")
    settings = get_settings()
    svc = get_notification_service()
    eligible, reason = svc.should_send_reminders(repo, project, current_user["id"])
    if not eligible:
        log = repo.create_communication_log(
            project_id=project_id,
            user_id=current_user["id"],
            channel="EMAIL",
            event_type="PENDING_APPROVAL_REMINDER",
            recipient="",
            subject="Reminder suppressed",
            message_body=reason,
            portal_url=None,
            status="SKIPPED",
            error_message=reason,
        )
        return NotificationDispatchSummaryOut(
            email_provider_configured=settings.email_configured,
            whatsapp_provider_configured=settings.whatsapp_configured,
            logs=[CommunicationLogOut(**log)],
        )

    prefs = repo.get_notification_preferences(project_id, current_user["id"]) or {}
    channels = []
    if prefs.get("email_enabled", True):
        channels.append("EMAIL")
    if prefs.get("whatsapp_enabled") and prefs.get("whatsapp_consent"):
        channels.append("WHATSAPP")
    if not channels:
        channels = ["EMAIL"]

    logs = svc.send_notifications(
        repo=repo,
        project=project,
        user_id=current_user["id"],
        event_type="PENDING_APPROVAL_REMINDER",
        channels=channels,
        portal_url=settings.frontend_base_url,
        dedup_key=f"remind:{project_id}",
    )
    repo.upsert_notification_preferences(
        project_id,
        current_user["id"],
        {"last_reminded_at": datetime.now(timezone.utc).isoformat()},
    )
    return NotificationDispatchSummaryOut(
        email_provider_configured=settings.email_configured,
        whatsapp_provider_configured=settings.whatsapp_configured,
        logs=[CommunicationLogOut(**row) for row in logs],
    )


# --- WhatsApp Business Cloud API Webhook ---
@router.get("/api/webhooks/whatsapp")
def verify_whatsapp_webhook(
    hub_mode: Optional[str] = Query(default=None, alias="hub.mode"),
    hub_verify_token: Optional[str] = Query(default=None, alias="hub.verify_token"),
    hub_challenge: Optional[str] = Query(default="", alias="hub.challenge"),
):
    settings = get_settings()
    configured = settings.whatsapp_verify_token.strip()
    if not configured or hub_mode != "subscribe" or hub_verify_token != configured:
        raise AuthenticationError("WhatsApp webhook verification failed.")
    return PlainTextResponse(content=hub_challenge or "")


@router.post("/api/webhooks/whatsapp")
async def receive_whatsapp_webhook(
    request: Request,
    x_hub_signature_256: Optional[str] = Header(default=None),
):
    raw_body = await request.body()
    settings = get_settings()
    if settings.whatsapp_app_secret.strip():
        if not get_notification_service().verify_whatsapp_signature(raw_body, x_hub_signature_256):
            raise AuthenticationError("Invalid WhatsApp webhook signature.")
    elif not settings.whatsapp_configured:
        return {"status": "not_configured", "received": False}
    return {"status": "ok", "received": True}
