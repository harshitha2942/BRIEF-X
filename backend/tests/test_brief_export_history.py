from conftest import register_and_auth


def test_brief_versioning_exports_and_history(client):
    auth = register_and_auth(client, "brief@example.com")
    pid = client.post(
        "/api/projects",
        headers=auth["headers"],
        json={
            "title": "E-Commerce Launch",
            "raw_request": "Build an e-commerce website with login, payment, products and delivery. I need it quickly.",
        },
    ).json()["id"]

    analyze = client.post(f"/api/projects/{pid}/analyze", headers=auth["headers"]).json()
    req_id = analyze["requirements"][0]["id"]

    # Human review edit on a requirement records a decision
    patch_resp = client.patch(
        f"/api/requirements/{req_id}",
        headers=auth["headers"],
        json={"human_review_status": "APPROVED", "decision_note": "Confirmed by PM"},
    )
    assert patch_resp.status_code == 200
    assert patch_resp.json()["human_review_status"] == "APPROVED"

    # Generate v1 draft brief: unanswered questions must appear in unresolved_questions, NOT confirmed_scope
    v1_resp = client.post(f"/api/projects/{pid}/brief", headers=auth["headers"], json={})
    assert v1_resp.status_code == 200
    v1 = v1_resp.json()
    assert v1["version_number"] == 1
    assert v1["approval_status"] == "DRAFT"
    assert len(v1["content"]["unresolved_questions"]) >= 1
    assert len(v1["content"]["assumptions_requiring_approval"]) >= 1

    # Approve edited brief -> creates v2, never overwrites v1
    edited_content = dict(v1["content"])
    edited_content["project_overview"] = "Approved E-Commerce MVP Brief (Edited by Founder)."
    v2_resp = client.post(
        f"/api/projects/{pid}/brief",
        headers=auth["headers"],
        json={"content": edited_content, "approve": True, "decision_note": "Approved for sprint 1"},
    )
    assert v2_resp.status_code == 200
    v2 = v2_resp.json()
    assert v2["version_number"] == 2
    assert v2["approval_status"] == "APPROVED"

    # Export PDF and DOCX
    pdf_resp = client.get(f"/api/projects/{pid}/export/pdf", headers=auth["headers"])
    assert pdf_resp.status_code == 200
    assert pdf_resp.headers["content-type"] == "application/pdf"
    assert pdf_resp.content.startswith(b"%PDF")

    docx_resp = client.get(f"/api/projects/{pid}/export/docx", headers=auth["headers"])
    assert docx_resp.status_code == 200
    assert "wordprocessingml" in docx_resp.headers["content-type"]
    assert docx_resp.content.startswith(b"PK")

    # History preserves both v1 and v2, decisions, and audit logs
    hist = client.get(f"/api/projects/{pid}/history", headers=auth["headers"]).json()
    version_numbers = [b["version_number"] for b in hist["brief_versions"]]
    assert version_numbers == [2, 1]
    assert len(hist["decisions"]) >= 2
    assert len(hist["audit_logs"]) >= 4
