import hashlib
import hmac
import smtplib
from datetime import datetime, timedelta, timezone
from email.message import EmailMessage
from typing import Any, Dict, List, Optional, Tuple

import httpx

from app.core.config import get_settings
from app.db.base import DatabaseRepository


def _build_template_content(
    event_type: str,
    project_title: str,
    portal_url: Optional[str],
    custom_message: Optional[str] = None,
) -> Tuple[str, str, str]:
    """Return (subject, plain_body, html_body) for supported notification events."""
    link_line = f"\n\nSecure Client Portal Link: {portal_url}" if portal_url else ""
    link_html = (
        f'<p><a href="{portal_url}" style="display:inline-block;padding:10px 18px;'
        f'background:#087E98;color:#fff;text-decoration:none;border-radius:8px;font-weight:600;">'
        f"Open BriefReady Client Portal</a></p>"
        if portal_url
        else ""
    )
    templates = {
        "CLARIFICATION_REQUEST": (
            f"[BriefReady] Clarification Needed: {project_title}",
            f"Hello,\n\nWe need your quick clarification on open questions for '{project_title}' so we can finalize the project brief.{link_line}",
        ),
        "SCOPE_APPROVAL_REQUEST": (
            f"[BriefReady] Scope Ready for Approval: {project_title}",
            f"Hello,\n\nThe project scope for '{project_title}' is ready for your review and approval.{link_line}",
        ),
        "PROPOSAL_APPROVAL_REQUEST": (
            f"[BriefReady] Project Proposal Ready for Review: {project_title}",
            f"Hello,\n\nThe project proposal for '{project_title}' is ready for your review and sign-off.{link_line}",
        ),
        "PROJECT_UPDATE": (
            f"[BriefReady] Project Update: {project_title}",
            f"Hello,\n\nThere is a new requirement or brief update on '{project_title}'.{link_line}",
        ),
        "PENDING_APPROVAL_REMINDER": (
            f"[BriefReady] Reminder: Pending Review on {project_title}",
            f"Hello,\n\nFriendly reminder that items are waiting for your response or approval on '{project_title}'.{link_line}",
        ),
        "LINK_EXPIRY_NOTICE": (
            f"[BriefReady] Access Link Expiring Soon: {project_title}",
            f"Hello,\n\nYour client portal link for '{project_title}' is approaching expiry. Please review pending items or request a fresh link.{link_line}",
        ),
        "CLIENT_RESPONSE_NOTIFICATION": (
            f"[BriefReady] Client Responded on {project_title}",
            f"Hello,\n\nYour client submitted clarification answers or feedback on '{project_title}'. Automatic revalidation ran; owner review is required.{link_line}",
        ),
    }
    subject, body = templates.get(
        event_type,
        (
            f"[BriefReady] Notification: {project_title}",
            f"Hello,\n\nUpdate regarding '{project_title}'.{link_line}",
        ),
    )
    if custom_message and custom_message.strip():
        body = f"{body}\n\nNote: {custom_message.strip()}"
    html_body = (
        f"<div style='font-family:Arial,sans-serif;color:#102449;max-width:600px;'>"
        f"<h2 style='color:#087E98;'>BriefReady AI</h2>"
        f"<p>{body.replace(chr(10), '<br/>')}</p>"
        f"{link_html}"
        f"</div>"
    )
    return subject, body, html_body


class NotificationService:
    """Real Email (Resend/SMTP) and WhatsApp Business Cloud API integration with dedup & audit logging."""

    @staticmethod
    def verify_whatsapp_signature(raw_body: bytes, signature_header: Optional[str]) -> bool:
        settings = get_settings()
        secret = settings.whatsapp_app_secret.strip()
        if not secret:
            return False
        if not signature_header or not signature_header.startswith("sha256="):
            return False
        expected = hmac.new(secret.encode("utf-8"), raw_body, hashlib.sha256).hexdigest()
        provided = signature_header.split("=", 1)[1].strip()
        return hmac.compare_digest(expected, provided)

    def send_notifications(
        self,
        repo: DatabaseRepository,
        project: Dict[str, Any],
        user_id: str,
        event_type: str,
        channels: List[str],
        portal_url: Optional[str] = None,
        custom_message: Optional[str] = None,
        dedup_key: Optional[str] = None,
    ) -> List[Dict[str, Any]]:
        settings = get_settings()
        prefs = repo.get_notification_preferences(project["id"], user_id) or {}
        existing_logs = repo.list_communication_logs_for_project(project["id"], user_id)

        subject, body, html_body = _build_template_content(
            event_type=event_type,
            project_title=project["title"],
            portal_url=portal_url,
            custom_message=custom_message,
        )

        logs_created: List[Dict[str, Any]] = []
        for raw_ch in channels:
            channel = raw_ch.strip().upper()
            if channel not in ("EMAIL", "WHATSAPP"):
                continue

            ch_dedup = f"{dedup_key}:{channel}" if dedup_key else None
            if ch_dedup and self._recently_logged(existing_logs, ch_dedup):
                logs_created.append(
                    repo.create_communication_log(
                        project_id=project["id"],
                        user_id=user_id,
                        channel=channel,
                        event_type=event_type,
                        recipient="",
                        subject=subject if channel == "EMAIL" else None,
                        message_body=body,
                        portal_url=portal_url,
                        status="SKIPPED",
                        dedup_key=ch_dedup,
                        error_message="Prevented duplicate notification within dedup window.",
                    )
                )
                continue

            if channel == "EMAIL":
                recipient = (prefs.get("client_email") or "").strip()
                if event_type == "CLIENT_RESPONSE_NOTIFICATION":
                    owner = repo.get_user_by_id(user_id)
                    recipient = (owner or {}).get("email", recipient)
                if not recipient:
                    logs_created.append(
                        repo.create_communication_log(
                            project_id=project["id"],
                            user_id=user_id,
                            channel="EMAIL",
                            event_type=event_type,
                            recipient="",
                            subject=subject,
                            message_body=body,
                            portal_url=portal_url,
                            status="SKIPPED",
                            error_message="No recipient email configured for this project.",
                        )
                    )
                    continue
                if not settings.email_configured:
                    logs_created.append(
                        repo.create_communication_log(
                            project_id=project["id"],
                            user_id=user_id,
                            channel="EMAIL",
                            event_type=event_type,
                            recipient=recipient,
                            subject=subject,
                            message_body=body,
                            portal_url=portal_url,
                            status="NOT_CONFIGURED",
                            dedup_key=ch_dedup,
                            error_message="Configure RESEND_API_KEY or SMTP_HOST/SMTP_FROM_EMAIL in backend environment to send live emails.",
                        )
                    )
                    continue
                status, msg_id, retries, err = self._deliver_email(recipient, subject, body, html_body)
                logs_created.append(
                    repo.create_communication_log(
                        project_id=project["id"],
                        user_id=user_id,
                        channel="EMAIL",
                        event_type=event_type,
                        recipient=recipient,
                        subject=subject,
                        message_body=body,
                        portal_url=portal_url,
                        status=status,
                        provider_message_id=msg_id,
                        dedup_key=ch_dedup,
                        retry_count=retries,
                        error_message=err,
                    )
                )
            else:
                recipient = (prefs.get("client_whatsapp") or "").strip()
                consent = bool(prefs.get("whatsapp_consent"))
                if not consent:
                    logs_created.append(
                        repo.create_communication_log(
                            project_id=project["id"],
                            user_id=user_id,
                            channel="WHATSAPP",
                            event_type=event_type,
                            recipient=recipient,
                            subject=None,
                            message_body=body,
                            portal_url=portal_url,
                            status="SKIPPED",
                            error_message="Explicit client WhatsApp consent is required before sending.",
                        )
                    )
                    continue
                if not recipient:
                    logs_created.append(
                        repo.create_communication_log(
                            project_id=project["id"],
                            user_id=user_id,
                            channel="WHATSAPP",
                            event_type=event_type,
                            recipient="",
                            subject=None,
                            message_body=body,
                            portal_url=portal_url,
                            status="SKIPPED",
                            error_message="No client WhatsApp number configured.",
                        )
                    )
                    continue
                if not settings.whatsapp_configured:
                    logs_created.append(
                        repo.create_communication_log(
                            project_id=project["id"],
                            user_id=user_id,
                            channel="WHATSAPP",
                            event_type=event_type,
                            recipient=recipient,
                            subject=None,
                            message_body=body,
                            portal_url=portal_url,
                            status="NOT_CONFIGURED",
                            dedup_key=ch_dedup,
                            error_message="Configure WHATSAPP_ACCESS_TOKEN and WHATSAPP_PHONE_NUMBER_ID to send WhatsApp Business templates.",
                        )
                    )
                    continue
                status, msg_id, retries, err = self._deliver_whatsapp_template(
                    recipient, project["title"], portal_url or ""
                )
                logs_created.append(
                    repo.create_communication_log(
                        project_id=project["id"],
                        user_id=user_id,
                        channel="WHATSAPP",
                        event_type=event_type,
                        recipient=recipient,
                        subject=None,
                        message_body=body,
                        portal_url=portal_url,
                        status=status,
                        provider_message_id=msg_id,
                        dedup_key=ch_dedup,
                        retry_count=retries,
                        error_message=err,
                    )
                )
        return logs_created

    def should_send_reminders(self, repo: DatabaseRepository, project: Dict[str, Any], user_id: str) -> Tuple[bool, str]:
        links = repo.list_share_links_for_project(project["id"], user_id)
        now = datetime.now(timezone.utc)
        active_links = []
        for lk in links:
            if lk.get("revoked_at"):
                continue
            exp = datetime.fromisoformat(str(lk["expires_at"]).replace("Z", "+00:00"))
            if exp.tzinfo is None:
                exp = exp.replace(tzinfo=timezone.utc)
            if exp > now:
                active_links.append(lk)
        if not active_links:
            return False, "No active (non-expired, non-revoked) share link exists."

        approvals = repo.list_client_approvals_for_project(project["id"], user_id)
        if any(a.get("decision") == "REJECTED" for a in approvals):
            return False, "Reminders stopped because client recorded a rejection decision."

        qs = repo.list_questions_for_project(project["id"], user_id)
        open_qs = any(q.get("status") == "OPEN" for q in qs)
        scope_approved = any(a.get("artifact_type") == "SCOPE" and a.get("decision") == "APPROVED" for a in approvals)
        prop_approved = any(a.get("artifact_type") == "PROPOSAL" and a.get("decision") == "APPROVED" for a in approvals)
        if not open_qs and scope_approved and prop_approved:
            return False, "Reminders stopped because all questions and client approvals are complete."

        return True, "Eligible for pending reminder."

    @staticmethod
    def _recently_logged(logs: List[Dict[str, Any]], dedup_key: str, window_minutes: int = 10) -> bool:
        cutoff = datetime.now(timezone.utc) - timedelta(minutes=window_minutes)
        for row in logs:
            if row.get("dedup_key") == dedup_key and row.get("status") in ("SENT", "NOT_CONFIGURED"):
                try:
                    dt = datetime.fromisoformat(str(row["created_at"]).replace("Z", "+00:00"))
                    if dt.tzinfo is None:
                        dt = dt.replace(tzinfo=timezone.utc)
                    if dt >= cutoff:
                        return True
                except Exception:
                    return True
        return False

    @staticmethod
    def _deliver_email(
        recipient: str, subject: str, text_body: str, html_body: str
    ) -> Tuple[str, Optional[str], int, Optional[str]]:
        settings = get_settings()
        last_err: Optional[str] = None
        for attempt in range(2):
            try:
                if settings.resend_api_key.strip():
                    sender = settings.resend_from_email.strip() or "BriefReady AI <onboarding@resend.dev>"
                    resp = httpx.post(
                        "https://api.resend.com/emails",
                        headers={
                            "Authorization": f"Bearer {settings.resend_api_key.strip()}",
                            "Content-Type": "application/json",
                        },
                        json={"from": sender, "to": [recipient], "subject": subject, "text": text_body, "html": html_body},
                        timeout=15.0,
                    )
                    resp.raise_for_status()
                    data = resp.json()
                    return "SENT", data.get("id"), attempt, None
                msg = EmailMessage()
                msg["Subject"] = subject
                msg["From"] = settings.smtp_from_email.strip()
                msg["To"] = recipient
                msg.set_content(text_body)
                msg.add_alternative(html_body, subtype="html")
                with smtplib.SMTP(settings.smtp_host.strip(), settings.smtp_port, timeout=15) as server:
                    if settings.smtp_use_tls:
                        server.starttls()
                    if settings.smtp_username.strip():
                        server.login(settings.smtp_username.strip(), settings.smtp_password)
                    server.send_message(msg)
                return "SENT", None, attempt, None
            except Exception as exc:
                last_err = str(exc)
        return "FAILED", None, 1, last_err

    @staticmethod
    def _deliver_whatsapp_template(
        recipient_phone: str, project_title: str, portal_url: str
    ) -> Tuple[str, Optional[str], int, Optional[str]]:
        settings = get_settings()
        phone_id = settings.whatsapp_phone_number_id.strip()
        url = f"https://graph.facebook.com/v21.0/{phone_id}/messages"
        payload = {
            "messaging_product": "whatsapp",
            "to": recipient_phone,
            "type": "template",
            "template": {
                "name": settings.whatsapp_template_name.strip() or "briefready_project_update",
                "language": {"code": settings.whatsapp_template_language.strip() or "en"},
                "components": [
                    {
                        "type": "body",
                        "parameters": [
                            {"type": "text", "text": project_title[:100]},
                            {"type": "text", "text": portal_url[:200] or "BriefReady Portal"},
                        ],
                    }
                ],
            },
        }
        last_err: Optional[str] = None
        for attempt in range(2):
            try:
                resp = httpx.post(
                    url,
                    headers={
                        "Authorization": f"Bearer {settings.whatsapp_access_token.strip()}",
                        "Content-Type": "application/json",
                    },
                    json=payload,
                    timeout=15.0,
                )
                resp.raise_for_status()
                data = resp.json()
                msgs = data.get("messages") or []
                msg_id = msgs[0].get("id") if msgs else None
                return "SENT", msg_id, attempt, None
            except Exception as exc:
                last_err = str(exc)
        return "FAILED", None, 1, last_err
