from app.main import app
from app.services.ai.factory import get_llm_provider
from conftest import DeterministicCaseLLM, register_and_auth


def test_case_1_ecommerce_analysis_and_clarification_validation(client):
    auth = register_and_auth(client, "ecom@example.com")
    create_resp = client.post(
        "/api/projects",
        headers=auth["headers"],
        json={
            "title": "E-Commerce MVP",
            "raw_request": "Build an e-commerce website with login, payment, products and delivery. I need it quickly.",
        },
    )
    assert create_resp.status_code == 201
    pid = create_resp.json()["id"]

    analyze_resp = client.post(f"/api/projects/{pid}/analyze", headers=auth["headers"])
    assert analyze_resp.status_code == 200
    data = analyze_resp.json()

    reqs_by_code = {r["code"]: r for r in data["requirements"]}
    assert reqs_by_code["REQ-001"]["status"] == "CONFIRMED"  # Login
    assert reqs_by_code["REQ-002"]["status"] == "CONFIRMED"  # Product Listings
    assert reqs_by_code["REQ-003"]["status"] == "AMBIGUOUS"  # Payment
    assert reqs_by_code["REQ-004"]["status"] == "AMBIGUOUS"  # Delivery
    assert reqs_by_code["REQ-005"]["status"] == "MISSING"    # Admin Product Management
    assert reqs_by_code["REQ-006"]["status"] == "MISSING"    # Launch Date

    # Confirmed items must carry evidence and span
    assert reqs_by_code["REQ-001"]["source_evidence"] == "login"
    assert reqs_by_code["REQ-001"]["source_span"] is not None

    initial_score = data["validation"]["completeness"]["score"]
    assert 0.0 < initial_score < 100.0

    # Answer clarification questions for Payment (REQ-003) and Launch Date (REQ-006)
    questions = data["questions"]
    assert len(questions) >= 2
    for q in questions:
        if q["related_requirement_code"] == "REQ-003":
            ans_resp = client.post(
                f"/api/questions/{q['id']}/answer",
                headers=auth["headers"],
                json={"answer": "Use Stripe for credit/debit cards and Apple Pay in USD."},
            )
            assert ans_resp.status_code == 200
            assert ans_resp.json()["status"] == "ANSWERED"
        elif q["related_requirement_code"] == "REQ-006":
            ans_resp = client.post(
                f"/api/questions/{q['id']}/answer",
                headers=auth["headers"],
                json={"answer": "MVP launch target is 8 weeks from kickoff."},
            )
            assert ans_resp.status_code == 200

    # Re-run deterministic validation -> updates status and increases completeness score
    val_resp = client.post(f"/api/projects/{pid}/validate", headers=auth["headers"])
    assert val_resp.status_code == 200
    val_data = val_resp.json()
    assert val_data["completeness"]["score"] > initial_score

    updated_reqs = {
        r["code"]: r
        for r in client.get(f"/api/projects/{pid}/requirements", headers=auth["headers"]).json()
    }
    assert updated_reqs["REQ-003"]["status"] == "CONFIRMED"
    assert "Client Clarification:" in updated_reqs["REQ-003"]["source_evidence"]
    assert updated_reqs["REQ-006"]["status"] == "CONFIRMED"


def test_case_2_contradictory_access_control(client):
    app.dependency_overrides[get_llm_provider] = lambda: DeterministicCaseLLM("contradiction")
    auth = register_and_auth(client, "conflict@example.com")
    pid = client.post(
        "/api/projects",
        headers=auth["headers"],
        json={
            "title": "Portal Access",
            "raw_request": "The application must be public, but only registered users can access any page.",
        },
    ).json()["id"]

    res = client.post(f"/api/projects/{pid}/analyze", headers=auth["headers"])
    assert res.status_code == 200
    data = res.json()
    statuses = [r["status"] for r in data["requirements"]]
    assert "CONFLICTING" in statuses
    conflict_findings = [
        f for f in data["validation"]["findings"] if f["rule"] == "CONTRADICTION_CHECK"
    ]
    assert len(conflict_findings) >= 1
    assert "reconcile" in conflict_findings[0]["message"].lower()


def test_case_3_hospital_mobile_friendly(client):
    app.dependency_overrides[get_llm_provider] = lambda: DeterministicCaseLLM("hospital")
    auth = register_and_auth(client, "hospital@example.com")
    pid = client.post(
        "/api/projects",
        headers=auth["headers"],
        json={
            "title": "Hospital App",
            "raw_request": "Build a mobile-friendly hospital appointment application.",
        },
    ).json()["id"]

    res = client.post(f"/api/projects/{pid}/analyze", headers=auth["headers"])
    assert res.status_code == 200
    reqs = {r["code"]: r for r in res.json()["requirements"]}
    assert reqs["REQ-001"]["status"] == "CONFIRMED"
    assert reqs["REQ-002"]["status"] == "MISSING"
    assert reqs["REQ-002"]["is_inferred"] is True
    assert reqs["REQ-003"]["status"] == "MISSING"
    # Automatic question generation ensures missing items produce clarification questions
    assert len(res.json()["questions"]) >= 2


def test_unverified_evidence_downgraded_and_duplicates_flagged(client):
    app.dependency_overrides[get_llm_provider] = lambda: DeterministicCaseLLM("unverified_evidence")
    auth = register_and_auth(client, "verify@example.com")
    pid = client.post(
        "/api/projects",
        headers=auth["headers"],
        json={"title": "Notes App", "raw_request": "Build a simple note taking app."},
    ).json()["id"]

    res = client.post(f"/api/projects/{pid}/analyze", headers=auth["headers"])
    assert res.status_code == 200
    reqs = {r["code"]: r for r in res.json()["requirements"]}
    assert reqs["REQ-001"]["status"] == "CONFIRMED"
    # Hallucinated evidence must NEVER stay CONFIRMED
    assert reqs["REQ-002"]["status"] != "CONFIRMED"
    assert reqs["REQ-002"]["needs_human_review"] is True

    # Duplicate check
    app.dependency_overrides[get_llm_provider] = lambda: DeterministicCaseLLM("duplicates")
    pid2 = client.post(
        "/api/projects",
        headers=auth["headers"],
        json={"title": "Task Portal", "raw_request": "Build a task portal with user authentication and login."},
    ).json()["id"]
    res2 = client.post(f"/api/projects/{pid2}/analyze", headers=auth["headers"])
    assert res2.status_code == 200
    dup_findings = [f for f in res2.json()["validation"]["findings"] if f["rule"] == "DUPLICATE_CHECK"]
    assert len(dup_findings) >= 1


def test_llm_failure_preserves_original_request(client):
    app.dependency_overrides[get_llm_provider] = lambda: DeterministicCaseLLM("unavailable")
    auth = register_and_auth(client, "fail@example.com")
    raw_text = "Build an analytics dashboard with CSV upload and role permissions."
    pid = client.post(
        "/api/projects",
        headers=auth["headers"],
        json={"title": "Analytics", "raw_request": raw_text},
    ).json()["id"]

    fail_resp = client.post(f"/api/projects/{pid}/analyze", headers=auth["headers"])
    assert fail_resp.status_code == 503

    # Original request and error status preserved
    proj = client.get(f"/api/projects/{pid}", headers=auth["headers"]).json()
    assert proj["raw_request"] == raw_text
    assert proj["status"] == "ANALYSIS_FAILED"
    assert proj["last_error"] is not None
