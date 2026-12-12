from conftest import register_and_auth

from app.core.config import Settings
from app.db.factory import get_repository
from app.main import app
from app.services.demo_seed_service import ensure_demo_account


def test_demo_account_seed_isolation_edit_and_export(client):
    repo = app.dependency_overrides[get_repository]()
    cfg = Settings(
        demo_user_email="harshu@gmail.com",
        demo_user_password="TestDemoStrong#Password99",
    )

    first = ensure_demo_account(repo, settings=cfg, sync_password=True)
    assert first["status"] == "ready"
    assert len(first["projects"]) == 3

    # Re-running setup reuses the existing demo user & 3 sample projects without duplicating
    second = ensure_demo_account(repo, settings=cfg, sync_password=True)
    assert second["user_id"] == first["user_id"]
    assert all(p["state"] == "reused" for p in second["projects"])

    # Demo user login succeeds and exposes is_demo=True (without leaking any password)
    login_resp = client.post(
        "/api/auth/login",
        json={"email": "harshu@gmail.com", "password": "TestDemoStrong#Password99"},
    )
    assert login_resp.status_code == 200
    body = login_resp.json()
    assert body["user"]["is_demo"] is True
    assert "password" not in body["user"]
    demo_headers = {"Authorization": f"Bearer {body['access_token']}"}

    # Demo user sees all 3 realistic sample projects
    projects_resp = client.get("/api/projects", headers=demo_headers)
    assert projects_resp.status_code == 200
    projects = projects_resp.json()
    assert len(projects) == 3

    # Verify each project has confirmed, missing, unclear, deliverables, questions, brief & PDF/DOCX export
    for proj in projects:
        pid = proj["id"]
        ana = client.get(f"/api/projects/{pid}/analysis", headers=demo_headers)
        assert ana.status_code == 200
        reqs = ana.json()["requirements"]
        qs = ana.json()["questions"]
        statuses = {r["status"] for r in reqs}
        categories = {r["category"] for r in reqs}
        assert {"CONFIRMED", "MISSING", "AMBIGUOUS"}.issubset(statuses)
        assert "DELIVERABLE" in categories
        assert len(qs) >= 3

        pdf = client.get(f"/api/projects/{pid}/export/pdf", headers=demo_headers)
        assert pdf.status_code == 200
        assert pdf.content[:4] == b"%PDF"

        docx = client.get(f"/api/projects/{pid}/export/docx", headers=demo_headers)
        assert docx.status_code == 200
        assert len(docx.content) > 500

    # Demo user can edit its own requirement
    first_pid = projects[0]["id"]
    reqs_first = client.get(f"/api/projects/{first_pid}/requirements", headers=demo_headers).json()
    target_req = reqs_first[0]
    patched = client.patch(
        f"/api/requirements/{target_req['id']}",
        headers=demo_headers,
        json={"description": f"{target_req['description']} (Edited in demo)"},
    )
    assert patched.status_code == 200
    assert "(Edited in demo)" in patched.json()["description"]

    # Normal user gets is_demo=False and cannot access demo projects
    normal = register_and_auth(client, "normaluser@example.com")
    assert normal["user"]["is_demo"] is False
    assert client.get("/api/projects", headers=normal["headers"]).json() == []
    assert client.get(f"/api/projects/{first_pid}", headers=normal["headers"]).status_code == 404
    assert client.get(f"/api/projects/{first_pid}/export/pdf", headers=normal["headers"]).status_code == 404
    assert (
        client.patch(
            f"/api/requirements/{target_req['id']}",
            headers=normal["headers"],
            json={"title": "Unauthorized"},
        ).status_code
        == 404
    )
