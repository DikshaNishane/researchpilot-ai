from app.tests.conftest import auth_headers


def test_health_and_system_status(client):
    r = client.get("/health")
    assert r.status_code == 200
    assert r.json()["status"] == "ok"
    assert r.json()["llm_configured"] is False

    s = client.get("/api/v1/system/status")
    assert s.status_code == 200
    assert "openalex" in s.json()["supported_academic_sources"]


def test_auth_register_login_me_and_reset(client):
    headers, user = auth_headers(client)
    me = client.get("/api/v1/auth/me", headers=headers)
    assert me.status_code == 200
    assert me.json()["email"] == user["email"]

    dup = client.post(
        "/api/v1/auth/register",
        json={"email": user["email"], "full_name": "Dup", "password": "StrongPass123!"},
    )
    assert dup.status_code == 409

    bad = client.post("/api/v1/auth/login", json={"email": user["email"], "password": "WrongPassword"})
    assert bad.status_code == 401

    forgot = client.post("/api/v1/auth/forgot-password", json={"email": user["email"]})
    assert forgot.status_code == 200
    token = forgot.json()["reset_token_preview"]
    assert token is not None

    reset = client.post(
        "/api/v1/auth/reset-password",
        json={"token": token, "new_password": "NewStrongPassword99!"},
    )
    assert reset.status_code == 200

    relogin = client.post(
        "/api/v1/auth/login",
        json={"email": user["email"], "password": "NewStrongPassword99!"},
    )
    assert relogin.status_code == 200


def test_dashboard_empty_states_and_user_isolation(client):
    h1, _ = auth_headers(client, email="user1@test.edu")
    h2, _ = auth_headers(client, email="user2@test.edu")

    dash = client.get("/api/v1/dashboard", headers=h1)
    assert dash.status_code == 200
    body = dash.json()
    assert body["total_projects"] == 0
    assert body["total_papers"] == 0
    assert body["total_gaps"] == 0

    proj = client.post(
        "/api/v1/projects",
        headers=h1,
        json={"title": "Agentic AI in Education", "domain": "EdTech", "year_from": 2021, "year_to": 2026},
    )
    assert proj.status_code == 201
    pid = proj.json()["id"]

    # User 2 must NOT be able to access User 1's project
    forbidden = client.get(f"/api/v1/projects/{pid}", headers=h2)
    assert forbidden.status_code == 404
