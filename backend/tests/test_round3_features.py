import hashlib
import hmac
import io
import uuid
from datetime import datetime, timedelta, timezone

from pypdf import PdfReader

from app.core.config import get_settings
from app.core.rate_limit import reset_rate_limits
from app.main import app
from app.models.schemas import (
    LLMAnalysisPayload,
    LLMClarificationQuestion,
    LLMExtractedRequirement,
    QuestionPriority,
    RequirementCategory,
    RequirementStatus,
)
from app.services.ai.base import LLMProvider
from app.services.ai.factory import get_llm_provider
from app.services.registry import get_export_service, get_language_service
from conftest import register_and_auth


class MultilingualMockLLM(LLMProvider):
    """Returns multilingual Telugu + English requirements preserving original Telugu evidence."""

    @property
    def provider_name(self) -> str:
        return "test-multilingual"

    def generate_structured(self, system_prompt, user_prompt, response_model):
        if response_model is LLMAnalysisPayload:
            return response_model(
                normalized_text=user_prompt,
                detected_language="te",
                language_confidence=0.94,
                is_mixed_language=True,
                requirements=[
                    LLMExtractedRequirement(
                        code="REQ-001",
                        title="Patient Appointment Booking",
                        description="Allow patients to book hospital appointments online.",
                        category=RequirementCategory.FUNCTIONAL,
                        status=RequirementStatus.CONFIRMED,
                        confidence_score=0.92,
                        source_evidence="మాకు ఆసుపత్రి అపాయింట్‌మెంట్ యాప్ కావాలి",
                        original_text="మాకు ఆసుపత్రి అపాయింట్‌మెంట్ యాప్ కావాలి",
                        original_language="te",
                        english_interpretation="We need a hospital appointment booking application.",
                        classification_reason="Explicitly stated in Telugu request.",
                        is_inferred=False,
                    ),
                    LLMExtractedRequirement(
                        code="REQ-002",
                        title="Translated Evidence Guard Test",
                        description="This item cites English translation not present verbatim.",
                        category=RequirementCategory.NON_FUNCTIONAL,
                        status=RequirementStatus.CONFIRMED,
                        confidence_score=0.90,
                        source_evidence="Must be fast and reliable on mobile devices",
                        original_text="మొబైల్‌లో వేగంగా పని చేయాలి",
                        original_language="te",
                        english_interpretation="Should work fast on mobile.",
                        classification_reason="Mock translated-only quote to verify span guard.",
                        is_inferred=False,
                    ),
                ],
                questions=[
                    LLMClarificationQuestion(
                        related_requirement_code="REQ-002",
                        question_text="ఏ పేమెంట్ గేట్‌వేలు మరియు భాషలు అవసరం?",
                        question_text_en="Which payment gateways and user roles are needed?",
                        preferred_language="te",
                        priority=QuestionPriority.HIGH,
                        impact_dimensions=["scope", "cost"],
                        explanation="Required for final architecture.",
                        suggested_options=["UPI + Cards", "UPI Only"],
                    )
                ],
            )
        raise AssertionError(f"Unexpected schema {response_model}")


def test_client_portal_security_revalidation_and_approvals(client):
    reset_rate_limits()
    owner = register_and_auth(client, "owner.portal@example.com")
    other = register_and_auth(client, "other.portal@example.com")

    pid = client.post(
        "/api/projects",
        headers=owner["headers"],
        json={
            "title": "Client Portal Test App",
            "raw_request": "Build an e-commerce website with login, payment, products and delivery. I need it quickly.",
        },
    ).json()["id"]

    ana = client.post(f"/api/projects/{pid}/analyze", headers=owner["headers"])
    assert ana.status_code == 200
    initial_score = ana.json()["validation"]["completeness"]["score"]
    reqs = ana.json()["requirements"]
    qs = ana.json()["questions"]

    # Generate Scope + Proposal so client can review & approve them
    assert client.post(f"/api/projects/{pid}/brief", headers=owner["headers"], json={}).status_code == 200
    assert client.post(f"/api/projects/{pid}/scope", headers=owner["headers"], json={}).status_code == 200
    assert client.post(f"/api/projects/{pid}/proposal", headers=owner["headers"], json={}).status_code == 200

    # Create share link
    link_resp = client.post(
        f"/api/projects/{pid}/share-links",
        headers=owner["headers"],
        json={
            "client_name": "Aarav Client",
            "client_email": "client@example.com",
            "preferred_language": "en",
            "expires_in_hours": 48,
        },
    )
    assert link_resp.status_code == 200
    link_data = link_resp.json()
    raw_token = link_data["share_token"]
    link_id = link_data["id"]

    # Raw token must NOT be exposed when listing share links
    listed = client.get(f"/api/projects/{pid}/share-links", headers=owner["headers"]).json()
    assert len(listed) == 1
    assert "share_token" not in listed[0]
    assert listed[0]["token_prefix"] == raw_token[:8]

    # Cross-user cannot list or revoke owner's share link
    assert client.get(f"/api/projects/{pid}/share-links", headers=other["headers"]).status_code == 404
    assert client.post(f"/api/share-links/{link_id}/revoke", headers=other["headers"]).status_code == 404

    # Invalid token fails cleanly
    assert client.get("/api/portal/not-a-real-token-123456").status_code == 404

    # Public client portal loads without user authentication and hides owner PII
    portal_resp = client.get(f"/api/portal/{raw_token}")
    assert portal_resp.status_code == 200
    portal = portal_resp.json()
    assert portal["title"] == "Client Portal Test App"
    assert "user_id" not in portal
    assert "owner.portal@example.com" not in str(portal)

    # Client submits clarification answer for REQ-003 (Payment) -> automatic revalidation
    q_payment = next(q for q in qs if q["related_requirement_code"] == "REQ-003")
    sub_resp = client.post(
        f"/api/portal/{raw_token}/clarifications",
        json={
            "client_name": "Aarav Client",
            "answers": [{"question_id": q_payment["id"], "answer": "Use Razorpay and Stripe for INR and USD cards."}],
            "additional_information": "Also include GST invoice download for Indian customers.",
        },
    )
    assert sub_resp.status_code == 200
    sub_data = sub_resp.json()
    assert sub_data["requires_owner_review"] is True
    assert sub_data["reanalysed_requirements_count"] >= 1
    assert sub_data["completeness"]["score"] >= initial_score
    assert len(sub_data["scope_impact_notes"]) >= 1
    assert len(sub_data["proposal_impact_notes"]) >= 1

    # Verify original_text is preserved and clarified item requires mandatory human review (NOT auto-approved)
    updated_reqs = client.get(f"/api/projects/{pid}/requirements", headers=owner["headers"]).json()
    req_003 = next(r for r in updated_reqs if r["code"] == "REQ-003")
    assert req_003["status"] == "CONFIRMED"
    assert req_003["needs_human_review"] is True
    assert req_003["human_review_status"] == "NEEDS_REVIEW"
    assert req_003["original_text"] == "payment"

    # Client approves Scope and rejects Proposal with comment
    app_scope = client.post(
        f"/api/portal/{raw_token}/approvals",
        json={"artifact_type": "SCOPE", "decision": "APPROVED", "client_name": "Aarav Client", "comment": "Scope looks great."},
    )
    assert app_scope.status_code == 200
    app_prop = client.post(
        f"/api/portal/{raw_token}/approvals",
        json={"artifact_type": "PROPOSAL", "decision": "REJECTED", "client_name": "Aarav Client", "comment": "Need phased milestones."},
    )
    assert app_prop.status_code == 200

    # Owner reviews activity and accepts client response
    activity = client.get(f"/api/projects/{pid}/client-activity", headers=owner["headers"]).json()
    assert len(activity["responses"]) >= 1
    assert len(activity["approvals"]) == 2
    rev = client.post(
        f"/api/client-responses/{activity['responses'][0]['id']}/review",
        headers=owner["headers"],
        json={"review_status": "ACCEPTED", "decision_note": "Approved Razorpay integration."},
    )
    assert rev.status_code == 200
    assert rev.json()["review_status"] == "ACCEPTED"

    # Revoking token blocks further portal access
    revoke_resp = client.post(f"/api/share-links/{link_id}/revoke", headers=owner["headers"])
    assert revoke_resp.status_code == 200
    assert revoke_resp.json()["is_active"] is False
    assert client.get(f"/api/portal/{raw_token}").status_code == 401

    # Expired token test (mutate expires_at directly via repo dependency override / repository check)
    link2 = client.post(
        f"/api/projects/{pid}/share-links",
        headers=owner["headers"],
        json={"client_name": "Expired Tester", "expires_in_hours": 1},
    ).json()
    from app.db.factory import get_repository
    repo = app.dependency_overrides[get_repository]()
    past = (datetime.now(timezone.utc) - timedelta(hours=2)).isoformat()
    # Direct SQL update on sqlite test repo to simulate past expiry
    with repo._lock, repo._connect() as conn:
        conn.execute("UPDATE client_share_links SET expires_at = ? WHERE id = ?", (past, link2["id"]))
    exp_get = client.get(f"/api/portal/{link2['share_token']}")
    assert exp_get.status_code == 401

    # Rate limit enforcement check
    reset_rate_limits()
    limit = get_settings().portal_rate_limit_per_minute
    for _ in range(limit):
        client.get("/api/portal/unknown-token-rate-limit-check")
    rate_hit = client.get("/api/portal/unknown-token-rate-limit-check")
    assert rate_hit.status_code == 429
    reset_rate_limits()


def test_multilingual_detection_evidence_preservation_and_pdf_rendering(client):
    lang_svc = get_language_service()
    assert lang_svc.detect_language("எங்களுக்கு ஆன்லைன் கடை மற்றும் UPI payment வேண்டும்").language_code == "ta"
    assert lang_svc.detect_language("హలో మాకు మొబైల్ యాప్ మరియు login కావాలి").language_code == "te"
    assert lang_svc.detect_language("हमें एक ई-कॉमर्स वेबसाइट और payment gateway चाहिए").language_code == "hi"

    app.dependency_overrides[get_llm_provider] = lambda: MultilingualMockLLM()
    auth = register_and_auth(client, "multi@example.com")
    pid = client.post(
        "/api/projects",
        headers=auth["headers"],
        json={
            "title": "Telugu Clinic Portal",
            "raw_request": "మాకు ఆసుపత్రి అపాయింట్‌మెంట్ యాప్ కావాలి. మొబైల్‌లో వేగంగా పని చేయాలి with UPI payment.",
        },
    ).json()["id"]

    res = client.post(f"/api/projects/{pid}/analyze", headers=auth["headers"])
    assert res.status_code == 200
    data = res.json()
    assert data["project"]["detected_language"] == "te"
    assert data["project"]["language_confidence"] >= 0.7

    reqs_by_code = {r["code"]: r for r in data["requirements"]}
    # Original Telugu verbatim evidence verified as CONFIRMED
    assert reqs_by_code["REQ-001"]["status"] == "CONFIRMED"
    assert reqs_by_code["REQ-001"]["original_language"] == "te"
    assert "మాకు ఆసుపత్రి" in reqs_by_code["REQ-001"]["original_text"]
    assert "hospital appointment" in reqs_by_code["REQ-001"]["english_interpretation"].lower()

    # Translated-only English quote not present verbatim MUST NOT pass as CONFIRMED
    assert reqs_by_code["REQ-002"]["status"] == "AMBIGUOUS"
    assert "UNVERIFIED_SOURCE_SPAN" in reqs_by_code["REQ-002"]["validation_flags"]

    # Questions preserve Telugu + English versions
    assert any(q["preferred_language"] == "te" and q["question_text_en"] for q in data["questions"])

    # Verify Multilingual PDF rendering embeds Noto Indic fonts cleanly across HI, TA, TE
    pdf_bytes = get_export_service().render_pdf(
        {"id": pid, "title": "Multilingual Brief", "detected_language": "te"},
        {
            "version_number": 1,
            "approval_status": "DRAFT",
            "created_at": "2026-12-10",
            "content": {
                "project_overview": "Hindi: ई-कॉमर्स | Tamil: தமிழ் | Telugu: తెలుగు | English: Checkout",
                "project_objectives": ["हमें ऑनलाइन भुगतान चाहिए", "தமிழ் மொழி ஆதரவு", "తెలుగు వినియోగదారుల కోసం"],
            },
        },
        requirements=data["requirements"],
        questions=data["questions"],
    )
    assert pdf_bytes.startswith(b"%PDF")
    reader = PdfReader(io.BytesIO(pdf_bytes))
    assert len(reader.pages) >= 1
    assert b"NotoSansDevanagari" in pdf_bytes
    assert b"NotoSansTamil" in pdf_bytes
    assert b"NotoSansTelugu" in pdf_bytes


def test_version_comparison_comments_change_impact_and_proposal_docx(client):
    auth = register_and_auth(client, "compare@example.com")
    pid = client.post(
        "/api/projects",
        headers=auth["headers"],
        json={
            "title": "Marketing Site",
            "raw_request": "Build a website with five pages and a contact form.",
        },
    ).json()["id"]

    ana = client.post(f"/api/projects/{pid}/analyze", headers=auth["headers"]).json()
    reqs = ana["requirements"]
    qs = ana["questions"]

    # Reviewer comment attached to REQ-001 (must not mutate source_evidence)
    orig_evidence = reqs[0].get("source_evidence")
    c_resp = client.post(
        f"/api/projects/{pid}/comments",
        headers=auth["headers"],
        json={"requirement_id": reqs[0]["id"], "comment_text": "Confirm responsive breakpoints.", "source_quote": orig_evidence},
    )
    assert c_resp.status_code == 200
    cid = c_resp.json()["id"]
    res_c = client.patch(f"/api/comments/{cid}", headers=auth["headers"], json={"status": "RESOLVED"})
    assert res_c.status_code == 200
    assert res_c.json()["status"] == "RESOLVED"

    # Update requirement + answer question + revalidate to generate v2 & v3 requirement snapshots
    client.patch(
        f"/api/requirements/{reqs[0]['id']}",
        headers=auth["headers"],
        json={"description": "Build a responsive 5-page marketing website.", "decision_note": "Clarified scope"},
    )
    if qs:
        client.post(f"/api/questions/{qs[0]['id']}/answer", headers=auth["headers"], json={"answer": "Confirmed 4 weeks."})
        client.post(f"/api/projects/{pid}/validate", headers=auth["headers"])

    # Compare versions
    cmp_resp = client.get(f"/api/projects/{pid}/compare", headers=auth["headers"])
    assert cmp_resp.status_code == 200
    cmp_data = cmp_resp.json()
    assert len(cmp_data["requirement_versions"]) >= 2
    assert (len(cmp_data["modified_requirements"]) + len(cmp_data["unchanged_requirements"])) >= 1

    # Change Impact Analysis: "five pages" -> "ten pages"
    imp_resp = client.post(
        f"/api/projects/{pid}/impact-analysis",
        headers=auth["headers"],
        json={"updated_request": "Build a website with ten pages and a contact form plus blog."},
    )
    assert imp_resp.status_code == 200
    imp = imp_resp.json()["summary"]
    assert imp["modified_count"] >= 1
    assert imp["workload_estimate_note"] == "Requires human estimation"
    assert imp["client_approval_required"] is True
    assert imp["human_review_required"] is True
    assert len(imp["affected_brief_sections"]) >= 1
    assert len(imp["affected_proposal_sections"]) >= 1

    # Generate Proposal & verify Proposal DOCX export
    client.post(f"/api/projects/{pid}/scope", headers=auth["headers"], json={})
    client.post(f"/api/projects/{pid}/proposal", headers=auth["headers"], json={})
    docx_resp = client.get(f"/api/projects/{pid}/proposal/export/docx", headers=auth["headers"])
    assert docx_resp.status_code == 200
    assert docx_resp.content.startswith(b"PK")


def test_notifications_consent_dedup_reminder_stop_and_webhooks(client):
    auth = register_and_auth(client, "comms@example.com")
    pid = client.post(
        "/api/projects",
        headers=auth["headers"],
        json={
            "title": "Notification Workflow",
            "raw_request": "Build an e-commerce website with login, payment, products and delivery. I need it quickly.",
        },
    ).json()["id"]
    client.post(f"/api/projects/{pid}/analyze", headers=auth["headers"])

    # Save prefs without WhatsApp consent
    pref_resp = client.put(
        f"/api/projects/{pid}/notifications/preferences",
        headers=auth["headers"],
        json={
            "client_email": "buyer@example.com",
            "client_whatsapp": "+919876543210",
            "email_enabled": True,
            "whatsapp_enabled": True,
            "whatsapp_consent": False,
            "reminder_hours": 12,
        },
    )
    assert pref_resp.status_code == 200

    # Dispatch without live SMTP/WhatsApp credentials -> honest NOT_CONFIGURED + SKIPPED (missing consent)
    send_resp = client.post(
        f"/api/projects/{pid}/notifications/send",
        headers=auth["headers"],
        json={"event_type": "CLARIFICATION_REQUEST", "channels": ["EMAIL", "WHATSAPP"]},
    )
    assert send_resp.status_code == 200
    logs = {l["channel"]: l for l in send_resp.json()["logs"]}
    assert logs["EMAIL"]["status"] in ("NOT_CONFIGURED", "SENT")
    assert logs["WHATSAPP"]["status"] == "SKIPPED"
    assert "consent" in (logs["WHATSAPP"]["error_message"] or "").lower()

    # Second send triggers deduplication prevention
    dup_resp = client.post(
        f"/api/projects/{pid}/notifications/send",
        headers=auth["headers"],
        json={"event_type": "CLARIFICATION_REQUEST", "channels": ["EMAIL"]},
    )
    assert dup_resp.json()["logs"][0]["status"] == "SKIPPED"

    # Reminder stops automatically when no active share link exists
    rem_resp = client.post(f"/api/projects/{pid}/notifications/remind", headers=auth["headers"])
    assert rem_resp.status_code == 200
    assert rem_resp.json()["logs"][0]["status"] == "SKIPPED"

    # WhatsApp webhook signature check
    settings = get_settings()
    orig_verify = settings.whatsapp_verify_token
    orig_secret = settings.whatsapp_app_secret
    try:
        settings.whatsapp_verify_token = "verify-xyz"
        settings.whatsapp_app_secret = "secret-abc"
        ok_hook = client.get("/api/webhooks/whatsapp?hub.mode=subscribe&hub.verify_token=verify-xyz&hub.challenge=999")
        assert ok_hook.status_code == 200 and ok_hook.text == "999"
        bad_hook = client.get("/api/webhooks/whatsapp?hub.mode=subscribe&hub.verify_token=wrong&hub.challenge=999")
        assert bad_hook.status_code == 401

        payload_bytes = b'{"entry":[]}'
        sig = "sha256=" + hmac.new(b"secret-abc", payload_bytes, hashlib.sha256).hexdigest()
        assert client.post("/api/webhooks/whatsapp", content=payload_bytes, headers={"X-Hub-Signature-256": sig}).status_code == 200
        assert client.post("/api/webhooks/whatsapp", content=payload_bytes, headers={"X-Hub-Signature-256": "sha256=bad"}).status_code == 401
    finally:
        settings.whatsapp_verify_token = orig_verify
        settings.whatsapp_app_secret = orig_secret


def test_production_urls_cors_strip_localhost_and_due_reminders(client):
    from app.core.config import Settings

    prod_cfg = Settings(
        app_env="production",
        debug=False,
        cors_origins="http://localhost:3000,http://127.0.0.1:3000,https://brief-x.vercel.app/",
        frontend_base_url="http://localhost:3000",
    )
    assert prod_cfg.cors_origin_list == ["https://brief-x.vercel.app"]
    assert prod_cfg.resolve_frontend_base_url() == ""
    assert prod_cfg.resolve_frontend_base_url("https://brief-x.vercel.app/") == "https://brief-x.vercel.app"

    auth = register_and_auth(client, "prodcheck@example.com")
    pid = client.post(
        "/api/projects",
        headers=auth["headers"],
        json={"title": "Prod URL Check", "raw_request": "Build an API portal with login and roles."},
    ).json()["id"]

    # Simulate browser Origin from Vercel when FRONTEND_BASE_URL is default localhost in production
    settings = get_settings()
    orig_env = settings.app_env
    orig_front = settings.frontend_base_url
    try:
        settings.app_env = "production"
        settings.frontend_base_url = "http://localhost:3000"
        share_res = client.post(
            f"/api/projects/{pid}/share-links",
            headers={**auth["headers"], "Origin": "https://brief-x.vercel.app"},
            json={"client_name": "Prod Client", "expires_in_hours": 24},
        )
        assert share_res.status_code == 200
        assert share_res.json()["portal_url"].startswith("https://brief-x.vercel.app/portal/")

        due_res = client.post(
            "/api/notifications/process-due-reminders",
            headers={**auth["headers"], "Origin": "https://brief-x.vercel.app"},
        )
        assert due_res.status_code == 200
        assert "due_projects" in due_res.json()
    finally:
        settings.app_env = orig_env
        settings.frontend_base_url = orig_front
