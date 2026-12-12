import logging
import uuid
from typing import Any, Dict, List, Optional

from app.core.config import Settings, get_settings
from app.core.security import hash_password
from app.db.base import DatabaseRepository
from app.db.supabase_repo import SupabaseRepository
from app.services.brief_generation_service import BriefGenerationService
from app.services.validation_service import ValidationService

logger = logging.getLogger(__name__)


def _span_for(raw_text: str, evidence: Optional[str]) -> Optional[Dict[str, int]]:
    if not evidence:
        return None
    idx = raw_text.find(evidence)
    if idx < 0:
        idx = raw_text.lower().find(evidence.lower())
    if idx < 0:
        return None
    return {"start_char": idx, "end_char": idx + len(evidence)}


def _build_demo_project_specs() -> List[Dict[str, Any]]:
    """Build 3 realistic, deterministic demo project payloads with verbatim source evidence."""

    website_raw = (
        "We need a modern B2B corporate website and client lead portal. "
        "Visitors must be able to explore our services, filter case studies by industry, "
        "and submit a guided project inquiry form that captures budget range and timeline. "
        "Marketing team members need a CMS dashboard to publish blog articles and update landing pages without developer help. "
        "The site must load quickly on mobile devices, meet WCAG 2.1 AA accessibility standards, "
        "and include deliverables for responsive web pages, CMS setup, and SEO metadata templates. "
        "Leads should sync to our CRM and analytics should track conversions cleanly."
    )

    ecommerce_raw = (
        "Build a scalable e-commerce web application for fashion and lifestyle brands. "
        "Shoppers must be able to register and log in securely, browse categorized product listings with size and color filters, "
        "manage a persistent shopping cart, apply discount coupon codes, and view order history. "
        "Store administrators need an admin portal to manage product inventory, pricing, and promotional campaigns. "
        "Deliverables include the customer storefront, admin product management console, and checkout workflow integration. "
        "We also need online payments, shipment tracking updates, and fast checkout performance during festive sales."
    )

    mobile_raw = (
        "Create a cross-platform mobile application for iOS and Android clinics to manage patient appointments. "
        "Patients must sign in via OTP or email, search doctors by specialty and availability, book or reschedule visits, "
        "and receive automated appointment reminder notifications. "
        "Clinicians need a mobile schedule view with upcoming visit notes and offline read access to daily appointment summaries. "
        "Deliverables include tested iOS and Android application builds, push notification templates, and a store deployment checklist. "
        "Data security and compliance are important, and patients may need quick video follow-ups later."
    )

    return [
        {
            "title": "Website Development: Corporate B2B & Lead Portal",
            "status": "VALIDATED",
            "raw_request": website_raw,
            "normalized_request": (
                "Develop a responsive, WCAG 2.1 AA-compliant B2B corporate website with service pages, "
                "industry-filterable case studies, guided lead capture form, non-technical marketing CMS, "
                "SEO templates, and CRM/analytics integration."
            ),
            "requirements": [
                {
                    "code": "REQ-001",
                    "title": "Service & Industry-Filterable Case Study Showcase",
                    "description": "Allow visitors to browse company services and filter case studies by industry vertical.",
                    "category": "FUNCTIONAL",
                    "status": "CONFIRMED",
                    "human_review_status": "APPROVED",
                    "confidence_score": 0.96,
                    "source_evidence": "explore our services, filter case studies by industry",
                    "classification_reason": "Explicitly stated as a core visitor capability in the client request.",
                },
                {
                    "code": "REQ-002",
                    "title": "Guided Project Inquiry & Lead Capture Form",
                    "description": "Provide a structured inquiry form capturing client budget range, timeline, and project goals.",
                    "category": "FUNCTIONAL",
                    "status": "CONFIRMED",
                    "human_review_status": "APPROVED",
                    "confidence_score": 0.95,
                    "source_evidence": "submit a guided project inquiry form that captures budget range and timeline",
                    "classification_reason": "Directly specified in the source request with field details.",
                },
                {
                    "code": "REQ-003",
                    "title": "Self-Service Marketing CMS Dashboard",
                    "description": "Enable marketing staff to publish blog articles and edit landing pages independently.",
                    "category": "USER_ROLE",
                    "status": "CONFIRMED",
                    "human_review_status": "APPROVED",
                    "confidence_score": 0.93,
                    "source_evidence": "Marketing team members need a CMS dashboard to publish blog articles and update landing pages without developer help.",
                    "classification_reason": "Marketing editor workflow and autonomy explicitly defined in client request.",
                },
                {
                    "code": "REQ-004",
                    "title": "Mobile Responsiveness & WCAG 2.1 AA Accessibility",
                    "description": "Ensure fast mobile page performance and full WCAG 2.1 AA accessibility compliance.",
                    "category": "NON_FUNCTIONAL",
                    "status": "CONFIRMED",
                    "human_review_status": "APPROVED",
                    "confidence_score": 0.94,
                    "source_evidence": "load quickly on mobile devices, meet WCAG 2.1 AA accessibility standards",
                    "classification_reason": "Explicit accessibility standard and mobile performance expectation stated.",
                },
                {
                    "code": "REQ-005",
                    "title": "Website Launch Deliverables Package",
                    "description": "Deliver responsive web pages, configured CMS workspace, and structured SEO metadata templates.",
                    "category": "DELIVERABLE",
                    "status": "CONFIRMED",
                    "human_review_status": "APPROVED",
                    "confidence_score": 0.95,
                    "source_evidence": "deliverables for responsive web pages, CMS setup, and SEO metadata templates",
                    "classification_reason": "Concrete deliverables explicitly listed in the client request.",
                },
                {
                    "code": "REQ-006",
                    "title": "CRM Lead Sync Target & Field Mapping",
                    "description": "Specify which CRM provider (e.g., HubSpot, Salesforce, Zoho) and webhook/API field mapping rules apply.",
                    "category": "DEPENDENCY",
                    "status": "AMBIGUOUS",
                    "human_review_status": "PENDING",
                    "confidence_score": 0.62,
                    "source_evidence": "Leads should sync to our CRM and analytics should track conversions cleanly.",
                    "classification_reason": "CRM integration is requested, but the target CRM platform and duplicate-handling rules are unspecified.",
                    "suggested_clarification": "Confirm the CRM vendor, required custom fields, and whether GA4 or Plausible is preferred for conversion tracking.",
                    "needs_human_review": True,
                },
                {
                    "code": "REQ-007",
                    "title": "Domain Migration, Hosting & Launch Deadline",
                    "description": "Define target launch deadline, existing domain DNS/SSL ownership, and 301 URL redirect expectations.",
                    "category": "DEADLINE",
                    "status": "MISSING",
                    "human_review_status": "PENDING",
                    "confidence_score": 0.55,
                    "source_evidence": None,
                    "classification_reason": "Hosting environment, DNS cutover responsibilities, and target launch date are omitted from the request.",
                    "suggested_clarification": "Provide target go-live date, current DNS/hosting provider, and legacy URLs needing redirects.",
                    "is_inferred": True,
                    "needs_human_review": True,
                },
            ],
            "questions": [
                {
                    "related_requirement_code": "REQ-006",
                    "question_text": "Which CRM platform should receive inquiry submissions, and what fields must be mapped?",
                    "priority": "CRITICAL",
                    "impact_dimensions": ["SCOPE", "DEPENDENCY", "COST"],
                    "explanation": "CRM API integration effort and authentication setup depend on the exact vendor and custom lead properties.",
                    "suggested_options": ["HubSpot CRM", "Salesforce", "Zoho CRM", "Webhook / CSV export only"],
                    "status": "OPEN",
                },
                {
                    "related_requirement_code": "REQ-007",
                    "question_text": "What is the target launch date, and do legacy website URLs require 301 SEO redirects?",
                    "priority": "HIGH",
                    "impact_dimensions": ["DELIVERY", "SCOPE"],
                    "explanation": "Preserving search rankings during launch requires mapping old URLs and scheduling DNS cutover milestones.",
                    "suggested_options": ["Within 4 weeks (with 301 redirect map)", "6-8 weeks (standard launch)", "New domain only"],
                    "status": "OPEN",
                },
                {
                    "related_requirement_code": "REQ-003",
                    "question_text": "Do you need multi-stage editorial approval before marketing blog posts go live?",
                    "priority": "MEDIUM",
                    "impact_dimensions": ["SCOPE"],
                    "explanation": "Determines whether CMS roles require separate Author and Publisher approval workflows.",
                    "suggested_options": ["Single publisher role", "Draft -> Review -> Publish workflow"],
                    "user_answer": "Single publisher role for marketing managers with draft preview.",
                    "status": "RESOLVED",
                },
            ],
        },
        {
            "title": "E-Commerce Application: Multi-Category Storefront & Admin",
            "status": "NEEDS_CLARIFICATION",
            "raw_request": ecommerce_raw,
            "normalized_request": (
                "Build a fashion and lifestyle e-commerce storefront with secure customer accounts, categorized product filtering, "
                "persistent cart, coupon promotions, order history, vendor admin console, online checkout, and order tracking."
            ),
            "requirements": [
                {
                    "code": "REQ-001",
                    "title": "Secure Customer Registration & Account Login",
                    "description": "Provide authenticated customer accounts with login, registration, and order history access.",
                    "category": "FUNCTIONAL",
                    "status": "CONFIRMED",
                    "human_review_status": "APPROVED",
                    "confidence_score": 0.96,
                    "source_evidence": "register and log in securely",
                    "classification_reason": "Customer authentication is explicitly stated in the request.",
                },
                {
                    "code": "REQ-002",
                    "title": "Categorized Catalog Browsing & Variant Filters",
                    "description": "Support product browsing by category with size and color attribute filtering.",
                    "category": "FUNCTIONAL",
                    "status": "CONFIRMED",
                    "human_review_status": "APPROVED",
                    "confidence_score": 0.95,
                    "source_evidence": "browse categorized product listings with size and color filters",
                    "classification_reason": "Catalog filtering attributes (category, size, color) are clearly stated.",
                },
                {
                    "code": "REQ-003",
                    "title": "Persistent Shopping Cart & Coupon Engine",
                    "description": "Maintain cart items across sessions, apply discount codes, and show historical orders.",
                    "category": "FUNCTIONAL",
                    "status": "CONFIRMED",
                    "human_review_status": "APPROVED",
                    "confidence_score": 0.94,
                    "source_evidence": "manage a persistent shopping cart, apply discount coupon codes, and view order history",
                    "classification_reason": "Cart, coupon, and order-history behaviors are explicitly confirmed.",
                },
                {
                    "code": "REQ-004",
                    "title": "Store Administrator Inventory & Pricing Console",
                    "description": "Provide role-restricted admin dashboard for managing SKUs, stock levels, pricing, and promotions.",
                    "category": "USER_ROLE",
                    "status": "CONFIRMED",
                    "human_review_status": "APPROVED",
                    "confidence_score": 0.95,
                    "source_evidence": "Store administrators need an admin portal to manage product inventory, pricing, and promotional campaigns.",
                    "classification_reason": "Admin role and core operational responsibilities are explicitly documented.",
                },
                {
                    "code": "REQ-005",
                    "title": "E-Commerce Platform Core Deliverables",
                    "description": "Deliver production customer storefront, admin product console, and documented checkout flow.",
                    "category": "DELIVERABLE",
                    "status": "CONFIRMED",
                    "human_review_status": "APPROVED",
                    "confidence_score": 0.95,
                    "source_evidence": "Deliverables include the customer storefront, admin product management console, and checkout workflow integration.",
                    "classification_reason": "Explicit deliverables listed in client brief.",
                },
                {
                    "code": "REQ-006",
                    "title": "Payment Gateway Providers & Tax/Currency Rules",
                    "description": "Clarify supported payment providers (Stripe, Razorpay, UPI, COD), refund flows, and tax/GST rules.",
                    "category": "AMBIGUOUS" if False else "FUNCTIONAL",
                    "status": "AMBIGUOUS",
                    "human_review_status": "PENDING",
                    "confidence_score": 0.58,
                    "source_evidence": "online payments, shipment tracking updates, and fast checkout performance",
                    "classification_reason": "'Online payments' is mentioned without specifying payment gateway providers, currencies, or COD support.",
                    "suggested_clarification": "Specify exact payment gateways, supported currencies, and tax invoice requirements.",
                    "needs_human_review": True,
                },
                {
                    "code": "REQ-007",
                    "title": "Shipping Carrier Integration & Tracking Webhooks",
                    "description": "Determine whether shipment tracking uses a 3PL aggregator (Shiprocket, EasyPost) or manual tracking IDs.",
                    "category": "DEPENDENCY",
                    "status": "AMBIGUOUS",
                    "human_review_status": "PENDING",
                    "confidence_score": 0.60,
                    "source_evidence": "shipment tracking updates",
                    "classification_reason": "Tracking updates are requested without defining carrier APIs or rate calculation rules.",
                    "suggested_clarification": "Confirm preferred shipping partner/aggregator and flat vs. live shipping rates.",
                    "needs_human_review": True,
                },
                {
                    "code": "REQ-008",
                    "title": "Return/Exchange Policy & Festive Sale Peak Concurrency",
                    "description": "Establish return window rules, refund automation SLA, and peak concurrent checkout load targets.",
                    "category": "CONSTRAINT",
                    "status": "MISSING",
                    "human_review_status": "PENDING",
                    "confidence_score": 0.52,
                    "source_evidence": None,
                    "classification_reason": "Return policies and measurable peak-traffic concurrency targets are not specified.",
                    "suggested_clarification": "Provide expected peak concurrent shoppers during sales and standard return window terms.",
                    "is_inferred": True,
                    "needs_human_review": True,
                },
            ],
            "questions": [
                {
                    "related_requirement_code": "REQ-006",
                    "question_text": "Which payment gateways and checkout methods must be supported (Stripe, Razorpay, UPI, Cash on Delivery)?",
                    "priority": "CRITICAL",
                    "impact_dimensions": ["SCOPE", "COST", "DEPENDENCY"],
                    "explanation": "Payment gateway selection affects compliance scope, webhook architecture, and settlement handling.",
                    "suggested_options": ["Razorpay (UPI/Cards/Netbanking)", "Stripe (Global Cards + Apple/Google Pay)", "Both Stripe + Razorpay", "Include Cash on Delivery"],
                    "status": "OPEN",
                },
                {
                    "related_requirement_code": "REQ-007",
                    "question_text": "How will shipping rates and live tracking updates be handled at fulfillment?",
                    "priority": "HIGH",
                    "impact_dimensions": ["DEPENDENCY", "DELIVERY"],
                    "explanation": "Shipping API integration vs. manual tracking upload significantly changes backend fulfillment effort.",
                    "suggested_options": ["Shiprocket / Delhivery API sync", "Shippo / EasyPost API", "Manual tracking link entry in Admin"],
                    "status": "OPEN",
                },
                {
                    "related_requirement_code": "REQ-008",
                    "question_text": "What return/exchange window and automated refund policy should apply after delivery?",
                    "priority": "HIGH",
                    "impact_dimensions": ["SCOPE", "COST"],
                    "explanation": "Self-service return RMA workflows require explicit eligibility rules and admin approval states.",
                    "suggested_options": ["7-day self-service exchange/refund", "14-day return window with admin approval", "Admin-only offline refunds in Phase 1"],
                    "status": "OPEN",
                },
            ],
        },
        {
            "title": "Mobile Application: Clinic Appointment & Telehealth App",
            "status": "ANALYZED",
            "raw_request": mobile_raw,
            "normalized_request": (
                "Develop an iOS and Android patient appointment booking mobile app featuring OTP/email sign-in, "
                "specialty doctor search, scheduling/rescheduling, push reminders, clinician schedule views with offline "
                "summary access, and future video follow-up readiness."
            ),
            "requirements": [
                {
                    "code": "REQ-001",
                    "title": "Cross-Platform iOS & Android Mobile Builds",
                    "description": "Support both Apple iOS and Google Android smartphones from a unified mobile codebase.",
                    "category": "NON_FUNCTIONAL",
                    "status": "CONFIRMED",
                    "human_review_status": "APPROVED",
                    "confidence_score": 0.96,
                    "source_evidence": "cross-platform mobile application for iOS and Android clinics",
                    "classification_reason": "Both mobile operating systems explicitly required.",
                },
                {
                    "code": "REQ-002",
                    "title": "Patient OTP/Email Authentication & Doctor Search",
                    "description": "Allow patients to sign in using OTP or email and search clinicians by specialty and slot availability.",
                    "category": "FUNCTIONAL",
                    "status": "CONFIRMED",
                    "human_review_status": "APPROVED",
                    "confidence_score": 0.95,
                    "source_evidence": "sign in via OTP or email, search doctors by specialty and availability, book or reschedule visits",
                    "classification_reason": "Auth methods, search filters, and booking actions explicitly detailed.",
                },
                {
                    "code": "REQ-003",
                    "title": "Clinician Mobile Schedule & Offline Daily Summary",
                    "description": "Provide doctors a schedule view with visit notes and offline-cached daily appointment summaries.",
                    "category": "USER_ROLE",
                    "status": "CONFIRMED",
                    "human_review_status": "APPROVED",
                    "confidence_score": 0.93,
                    "source_evidence": "Clinicians need a mobile schedule view with upcoming visit notes and offline read access to daily appointment summaries.",
                    "classification_reason": "Clinician persona capabilities and offline constraint clearly specified.",
                },
                {
                    "code": "REQ-004",
                    "title": "Mobile Release & Store Deployment Deliverables",
                    "description": "Deliver tested iOS/Android builds, notification templates, and App Store/Play Store release checklist.",
                    "category": "DELIVERABLE",
                    "status": "CONFIRMED",
                    "human_review_status": "APPROVED",
                    "confidence_score": 0.95,
                    "source_evidence": "Deliverables include tested iOS and Android application builds, push notification templates, and a store deployment checklist.",
                    "classification_reason": "All three mobile deliverables are explicitly enumerated.",
                },
                {
                    "code": "REQ-005",
                    "title": "Telehealth Video Consultation Scope & Timeline",
                    "description": "Clarify whether real-time video consultations are included in MVP Phase 1 or deferred to Phase 2.",
                    "category": "FUNCTIONAL",
                    "status": "AMBIGUOUS",
                    "human_review_status": "PENDING",
                    "confidence_score": 0.57,
                    "source_evidence": "patients may need quick video follow-ups later",
                    "classification_reason": "'Later' is ambiguous regarding whether WebRTC/video SDK scaffolding belongs in MVP or Phase 2.",
                    "suggested_clarification": "Confirm whether Phase 1 excludes live video calls cleanly or requires SDK integration.",
                    "needs_human_review": True,
                },
                {
                    "code": "REQ-006",
                    "title": "Healthcare Data Privacy Standard & Audit Scope",
                    "description": "Identify applicable healthcare privacy regulations (HIPAA, DPDP Act, ABDM, GDPR) and encryption rules.",
                    "category": "CONSTRAINT",
                    "status": "MISSING",
                    "human_review_status": "PENDING",
                    "confidence_score": 0.50,
                    "source_evidence": None,
                    "classification_reason": "'Data security and compliance are important' lacks specific regulatory frameworks or audit requirements.",
                    "suggested_clarification": "Confirm country jurisdiction and mandatory healthcare compliance standard (HIPAA / DPDP / GDPR).",
                    "is_inferred": True,
                    "needs_human_review": True,
                },
                {
                    "code": "REQ-007",
                    "title": "Clinic EMR/EHR Calendar Sync & SMS Provider",
                    "description": "Identify external clinic calendar/EMR APIs and SMS OTP gateway credentials needed for production.",
                    "category": "DEPENDENCY",
                    "status": "MISSING",
                    "human_review_status": "PENDING",
                    "confidence_score": 0.54,
                    "source_evidence": None,
                    "classification_reason": "No SMS OTP vendor or existing clinic EMR system integration details are provided.",
                    "suggested_clarification": "Specify SMS OTP provider (Twilio, MSG91) and whether clinics have an existing EMR API.",
                    "is_inferred": True,
                    "needs_human_review": True,
                },
            ],
            "questions": [
                {
                    "related_requirement_code": "REQ-006",
                    "question_text": "Which healthcare data privacy regulation applies (HIPAA, India DPDP Act, or GDPR) for patient records?",
                    "priority": "CRITICAL",
                    "impact_dimensions": ["SCOPE", "COST", "DELIVERY"],
                    "explanation": "Compliance standard determines PHI encryption, audit retention, BAA hosting, and App Store medical review checks.",
                    "suggested_options": ["India DPDP Act", "US HIPAA compliance (with BAA)", "EU GDPR", "Phase 1 non-PHI scheduling only"],
                    "status": "OPEN",
                },
                {
                    "related_requirement_code": "REQ-005",
                    "question_text": "Should live telehealth video calling be deferred out of Phase 1 MVP scope?",
                    "priority": "HIGH",
                    "impact_dimensions": ["SCOPE", "COST"],
                    "explanation": "Including real-time video (Agora/Twilio/Daily) adds significant mobile SDK, TURN server, and QA complexity.",
                    "suggested_options": ["Exclude from Phase 1 (Phase 2 add-on)", "Include external video meeting links only", "Include full embedded video in Phase 1"],
                    "status": "OPEN",
                },
                {
                    "related_requirement_code": "REQ-007",
                    "question_text": "Which SMS provider will handle mobile OTP login verification and appointment alerts?",
                    "priority": "MEDIUM",
                    "impact_dimensions": ["DEPENDENCY", "COST"],
                    "explanation": "OTP delivery reliability requires DLT/carrier registration and API credentials from the chosen vendor.",
                    "suggested_options": ["Firebase Phone Auth", "Twilio Verify", "MSG91 (India DLT)"],
                    "status": "OPEN",
                },
            ],
        },
    ]


def _resolve_supabase_auth_user_id(client: Any, email: str) -> Optional[str]:
    target = email.strip().lower()
    page = 1
    while page <= 20:
        res = client.auth.admin.list_users(page=page, per_page=100)
        users = getattr(res, "users", res) or []
        for u in users:
            if (getattr(u, "email", "") or "").strip().lower() == target:
                return str(u.id)
        if len(users) < 100:
            break
        page += 1
    return None


def ensure_demo_account(
    repo: DatabaseRepository,
    settings: Optional[Settings] = None,
    sync_password: bool = True,
) -> Dict[str, Any]:
    """
    Idempotently create or reuse the configured permanent demo account and seed its 3 sample projects.
    Never prints, logs, or returns passwords/secrets.
    """
    cfg = settings or get_settings()
    demo_email = (cfg.demo_user_email or "").strip().lower()
    demo_password = cfg.demo_user_password or ""
    if not demo_email or not demo_password:
        return {"status": "skipped", "reason": "demo_credentials_not_configured"}

    demo_full_name = "BriefReady Demo"
    user_id: Optional[str] = None
    user_action = "reused"

    if isinstance(repo, SupabaseRepository):
        existing_uid = _resolve_supabase_auth_user_id(repo.client, demo_email)
        if existing_uid:
            user_id = existing_uid
            if sync_password:
                repo.client.auth.admin.update_user_by_id(
                    existing_uid,
                    {
                        "password": demo_password,
                        "email_confirm": True,
                        "user_metadata": {"full_name": demo_full_name, "is_demo": True},
                    },
                )
                user_action = "updated"
        else:
            created = repo.client.auth.admin.create_user(
                {
                    "email": demo_email,
                    "password": demo_password,
                    "email_confirm": True,
                    "user_metadata": {"full_name": demo_full_name, "is_demo": True},
                }
            )
            if not created.user:
                raise RuntimeError("Failed to create Supabase Auth user for demo account.")
            user_id = str(created.user.id)
            user_action = "created"

        profile = repo.get_user_by_id(user_id)
        if not profile:
            repo.create_user(email=demo_email, full_name=demo_full_name, user_id=user_id)
    else:
        existing_profile = repo.get_user_by_email(demo_email)
        if existing_profile:
            user_id = existing_profile["id"]
            user_action = "reused"
        else:
            pw_hash = hash_password(demo_password)
            created_profile = repo.create_user(
                email=demo_email,
                full_name=demo_full_name,
                password_hash=pw_hash,
            )
            user_id = created_profile["id"]
            user_action = "created"

    assert user_id is not None

    existing_projects = repo.list_projects_for_user(user_id, limit=100, offset=0)
    by_title = {p["title"]: p for p in existing_projects}

    validator = ValidationService()
    brief_svc = BriefGenerationService()
    seeded_projects: List[Dict[str, str]] = []

    for spec in _build_demo_project_specs():
        title = spec["title"]
        proj = by_title.get(title)
        if not proj:
            proj = repo.create_project(
                user_id=user_id,
                title=title,
                raw_request=spec["raw_request"],
            )
            action_state = "created"
        else:
            action_state = "reused"

        existing_reqs = repo.list_requirements_for_project(proj["id"], user_id)
        if not existing_reqs:
            raw_text = spec["raw_request"]
            req_rows: List[Dict[str, Any]] = []
            code_to_id: Dict[str, str] = {}
            for req in spec["requirements"]:
                req_id = str(uuid.uuid4())
                code_to_id[req["code"]] = req_id
                evidence = req.get("source_evidence")
                req_rows.append(
                    {
                        "id": req_id,
                        "code": req["code"],
                        "title": req["title"],
                        "description": req["description"],
                        "category": req["category"],
                        "status": req["status"],
                        "human_review_status": req.get("human_review_status", "PENDING"),
                        "confidence_score": req["confidence_score"],
                        "source_evidence": evidence,
                        "source_span": _span_for(raw_text, evidence),
                        "classification_reason": req["classification_reason"],
                        "suggested_clarification": req.get("suggested_clarification"),
                        "is_inferred": req.get("is_inferred", False),
                        "needs_human_review": req.get("needs_human_review", False),
                        "validation_flags": [],
                        "depends_on": [],
                        "conflict_with": [],
                        "original_text": evidence or req["description"],
                        "original_language": "en",
                        "language_confidence": 1.0,
                        "english_interpretation": req["description"],
                    }
                )

            q_rows: List[Dict[str, Any]] = []
            for q in spec["questions"]:
                code = q.get("related_requirement_code")
                q_rows.append(
                    {
                        "id": str(uuid.uuid4()),
                        "requirement_id": code_to_id.get(code) if code else None,
                        "related_requirement_code": code,
                        "question_text": q["question_text"],
                        "priority": q["priority"],
                        "impact_dimensions": q.get("impact_dimensions", []),
                        "explanation": q["explanation"],
                        "suggested_options": q.get("suggested_options", []),
                        "user_answer": q.get("user_answer"),
                        "status": q.get("status", "OPEN"),
                        "preferred_language": "en",
                        "question_text_en": q["question_text"],
                    }
                )

            saved_reqs = repo.replace_requirements_for_project(proj["id"], user_id, req_rows)
            saved_qs = repo.replace_questions_for_project(proj["id"], user_id, q_rows)

            proj_with_norm = repo.update_project(
                proj["id"],
                user_id,
                {
                    "normalized_request": spec["normalized_request"],
                    "status": spec["status"],
                },
            ) or proj

            validated_reqs, validated_qs, validation = validator.validate_project(
                proj_with_norm, saved_reqs, saved_qs
            )
            repo.update_project(
                proj["id"],
                user_id,
                {
                    "normalized_request": spec["normalized_request"],
                    "status": spec["status"],
                    "completeness_score": validation.completeness.score,
                    "completeness_breakdown": validation.completeness.model_dump(),
                },
            )

            existing_brief = repo.get_latest_brief_version(proj["id"], user_id)
            if not existing_brief:
                brief_content = brief_svc.generate_brief(
                    proj_with_norm, validated_reqs, validated_qs, llm=None
                )
                repo.create_brief_version(
                    project_id=proj["id"],
                    user_id=user_id,
                    approval_status=brief_content.approval_status.value,
                    content=brief_content.model_dump(),
                    decision_note="Initial structured brief generated for demo workspace.",
                )

            repo.create_audit_log(
                user_id=user_id,
                project_id=proj["id"],
                event_type="DEMO_PROJECT_SEEDED",
                summary=f"Seeded realistic sample project '{title}' for demo account.",
            )
            action_state = "seeded"

        seeded_projects.append({"id": proj["id"], "title": title, "state": action_state})

    return {
        "status": "ready",
        "user_id": user_id,
        "email": demo_email,
        "user_action": user_action,
        "projects": seeded_projects,
    }


def ensure_demo_account_on_startup() -> None:
    """Safely ensure demo user/projects exist on Supabase startup without blocking boot."""
    cfg = get_settings()
    if not cfg.demo_seed_on_startup:
        return
    if cfg.active_storage_backend != "supabase":
        return
    if not (cfg.demo_user_email and cfg.demo_user_password):
        return
    try:
        from app.db.factory import get_repository

        repo = get_repository()
        ensure_demo_account(repo, settings=cfg, sync_password=False)
    except Exception as exc:
        logger.warning("Non-fatal demo account startup verification skipped: %s", exc)
