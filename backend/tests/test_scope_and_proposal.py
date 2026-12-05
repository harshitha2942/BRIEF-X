import io

from pypdf import PdfReader

from conftest import register_and_auth


def test_scope_and_proposal_workflow_and_guards(client):
    user_a = register_and_auth(client, "scope_a@example.com")
    user_b = register_and_auth(client, "scope_b@example.com")

    # User A creates project & runs analysis
    proj_a = client.post(
        "/api/projects",
        headers=user_a["headers"],
        json={
            "title": "Storefront MVP",
            "raw_request": "Build an e-commerce website with login, payment, products and delivery. I need it quickly.",
        },
    ).json()
    pid_a = proj_a["id"]
    ana_a = client.post(f"/api/projects/{pid_a}/analyze", headers=user_a["headers"]).json()

    # User B creates a separate project (must never mix)
    proj_b = client.post(
        "/api/projects",
        headers=user_b["headers"],
        json={
            "title": "Clinic Booking",
            "raw_request": "Build a mobile-friendly hospital appointment application.",
        },
    ).json()
    pid_b = proj_b["id"]

    # User A approves REQ-001 (Login) and explicitly rejects REQ-004 (Delivery)
    reqs_by_code = {r["code"]: r for r in ana_a["requirements"]}
    client.patch(
        f"/api/requirements/{reqs_by_code['REQ-001']['id']}",
        headers=user_a["headers"],
        json={"human_review_status": "APPROVED", "decision_note": "Approved login"},
    )
    client.patch(
        f"/api/requirements/{reqs_by_code['REQ-004']['id']}",
        headers=user_a["headers"],
        json={"human_review_status": "REJECTED", "decision_note": "Client excluded delivery"},
    )

    # Generate Brief first
    client.post(f"/api/projects/{pid_a}/brief", headers=user_a["headers"], json={})

    # 1. Generate Scope -> check Included, Excluded (explicit vs not in approved), Additional AI suggestions, and warnings
    scope_resp = client.post(f"/api/projects/{pid_a}/scope", headers=user_a["headers"], json={})
    assert scope_resp.status_code == 200, scope_resp.text
    scope_v1 = scope_resp.json()
    assert scope_v1["approval_status"] == "DRAFT"
    sc = scope_v1["content"]

    assert any("REQ-001" in item for item in sc["included_features"])
    assert any("REQ-004" in item for item in sc["explicitly_excluded"])
    assert any("REQ-005" in item or "REQ-006" in item for item in sc["not_in_approved_scope"])
    assert len(sc["additional_requirements"]) >= 1
    assert sc["additional_requirements"][0]["requires_separate_approval"] is True
    assert sc["additional_requirements"][0]["ai_suggested"] is True
    assert len(sc["unresolved_warnings"]) >= 1

    # 2. Approve Scope (kept separate from Proposal approval)
    scope_v2 = client.post(
        f"/api/projects/{pid_a}/scope",
        headers=user_a["headers"],
        json={"content": sc, "approve": True, "decision_note": "Scope signed off"},
    ).json()
    assert scope_v2["version_number"] == 2
    assert scope_v2["approval_status"] == "APPROVED"

    # 3. Generate Proposal WITHOUT cost/timeline/client_name -> anti-hallucination guard MUST set "To be confirmed"
    prop_v1_resp = client.post(f"/api/projects/{pid_a}/proposal", headers=user_a["headers"], json={})
    assert prop_v1_resp.status_code == 200, prop_v1_resp.text
    prop_v1 = prop_v1_resp.json()
    assert prop_v1["approval_status"] == "DRAFT"
    pc1 = prop_v1["content"]
    assert pc1["client_name"] == "To be confirmed"
    assert pc1["estimated_cost"] == "To be confirmed"
    assert pc1["timeline_and_milestones"] == ["To be confirmed"]
    assert pc1["approval_section"]["scope_approval_status"] == "APPROVED"
    assert pc1["approval_section"]["approval_status"] == "DRAFT"
    assert any("[Optional" in opt for opt in pc1["optional_features"])

    # 4. Generate/Approve Proposal WITH explicit user-supplied cost, client_name, and timeline
    prop_v2 = client.post(
        f"/api/projects/{pid_a}/proposal",
        headers=user_a["headers"],
        json={
            "client_name": "Acme Retail Pvt Ltd",
            "estimated_cost": "$12,500 USD",
            "timeline_input": "Week 1: Design; Week 4: Storefront Beta; Week 6: Launch",
            "approve": True,
            "regenerate": True,
            "decision_note": "Proposal approved for Acme",
        },
    ).json()
    assert prop_v2["version_number"] == 2
    assert prop_v2["approval_status"] == "APPROVED"
    assert prop_v2["content"]["client_name"] == "Acme Retail Pvt Ltd"
    assert prop_v2["content"]["estimated_cost"] == "$12,500 USD"
    assert len(prop_v2["content"]["timeline_and_milestones"]) == 3

    # 5. Export Proposal PDF and inspect text
    pdf_resp = client.get(f"/api/projects/{pid_a}/proposal/export/pdf", headers=user_a["headers"])
    assert pdf_resp.status_code == 200
    assert pdf_resp.headers["content-type"] == "application/pdf"
    assert pdf_resp.content.startswith(b"%PDF")
    pdf_text = "\n".join(
        (page.extract_text() or "") for page in PdfReader(io.BytesIO(pdf_resp.content)).pages
    )
    assert "Acme Retail Pvt Ltd" in pdf_text
    assert "$12,500 USD" in pdf_text
    assert "Terms and Conditions" in pdf_text
    assert "Approval & Sign-Off" in pdf_text

    # 6. Cross-user & multi-client isolation
    assert client.get(f"/api/projects/{pid_a}/scope", headers=user_b["headers"]).status_code == 404
    assert client.get(f"/api/projects/{pid_a}/proposal", headers=user_b["headers"]).status_code == 404
    assert client.get(f"/api/projects/{pid_a}/proposal/export/pdf", headers=user_b["headers"]).status_code == 404
    assert client.get(f"/api/projects/{pid_b}/scope", headers=user_a["headers"]).status_code == 404
