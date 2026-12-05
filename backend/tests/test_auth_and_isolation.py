from conftest import register_and_auth


def test_signup_login_and_me(client):
    auth = register_and_auth(client, "founder@trinetra.dev", full_name="Founder One")
    me_resp = client.get("/api/auth/me", headers=auth["headers"])
    assert me_resp.status_code == 200
    assert me_resp.json()["email"] == "founder@trinetra.dev"

    # Duplicate signup fails with 409
    dup_resp = client.post(
        "/api/auth/signup",
        json={"email": "founder@trinetra.dev", "password": "StrongPass123!", "full_name": "Dup"},
    )
    assert dup_resp.status_code == 409

    # Wrong password rejected
    bad_login = client.post(
        "/api/auth/login",
        json={"email": "founder@trinetra.dev", "password": "WrongPassword"},
    )
    assert bad_login.status_code == 401

    # Correct login succeeds
    good_login = client.post(
        "/api/auth/login",
        json={"email": "founder@trinetra.dev", "password": "StrongPass123!"},
    )
    assert good_login.status_code == 200
    assert "access_token" in good_login.json()


def test_protected_routes_require_auth(client):
    assert client.get("/api/projects").status_code == 401
    assert client.post("/api/projects", json={"title": "Test", "raw_request": "Build an app today"}).status_code == 401


def test_cross_user_project_isolation(client):
    user_a = register_and_auth(client, "alice@example.com")
    user_b = register_and_auth(client, "bob@example.com")

    created = client.post(
        "/api/projects",
        headers=user_a["headers"],
        json={
            "title": "Alice Secret App",
            "raw_request": "Build an e-commerce website with login, payment, products and delivery.",
        },
    )
    assert created.status_code == 201
    project_id = created.json()["id"]

    # Analyze as Alice so requirements & questions exist
    analyze_resp = client.post(f"/api/projects/{project_id}/analyze", headers=user_a["headers"])
    assert analyze_resp.status_code == 200
    req_id = analyze_resp.json()["requirements"][0]["id"]
    q_id = analyze_resp.json()["questions"][0]["id"]

    # Bob cannot list, read, analyze, patch, answer, generate brief, export, or delete Alice's project
    assert client.get("/api/projects", headers=user_b["headers"]).json() == []
    assert client.get(f"/api/projects/{project_id}", headers=user_b["headers"]).status_code == 404
    assert client.post(f"/api/projects/{project_id}/analyze", headers=user_b["headers"]).status_code == 404
    assert client.get(f"/api/projects/{project_id}/requirements", headers=user_b["headers"]).status_code == 404
    assert client.patch(
        f"/api/requirements/{req_id}",
        headers=user_b["headers"],
        json={"title": "Hijacked"},
    ).status_code == 404
    assert client.post(
        f"/api/questions/{q_id}/answer",
        headers=user_b["headers"],
        json={"answer": "Hijacked"},
    ).status_code == 404
    assert client.post(f"/api/projects/{project_id}/brief", headers=user_b["headers"]).status_code == 404
    assert client.get(f"/api/projects/{project_id}/export/pdf", headers=user_b["headers"]).status_code == 404
    assert client.delete(f"/api/projects/{project_id}", headers=user_b["headers"]).status_code == 404
