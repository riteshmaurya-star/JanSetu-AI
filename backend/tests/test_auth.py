from __future__ import annotations

from tests.conftest import csrf_headers, login_user, register_citizen


def test_register_citizen_success(client):
    res = client.post(
        "/api/v1/auth/register",
        json={
            "email": "citizen1@example.com",
            "display_name": "Citizen One",
            "password": "StrongPassword123!",
        },
    )
    assert res.status_code == 201
    data = res.json()
    assert data["email"] == "citizen1@example.com"
    assert data["role"] == "citizen"
    assert "password_hash" not in data
    assert "session" in res.cookies


def test_register_cannot_self_assign_admin_or_officer(client):
    res = client.post(
        "/api/v1/auth/register",
        json={
            "email": "hacker@example.com",
            "display_name": "Role Escalation Attempt",
            "password": "StrongPassword123!",
            "role": "admin",
        },
    )
    assert res.status_code == 201
    data = res.json()
    assert data["role"] == "citizen"

    # Also verify officer cannot be self-assigned
    res2 = client.post(
        "/api/v1/auth/register",
        json={
            "email": "hacker2@example.com",
            "display_name": "Officer Escalation Attempt",
            "password": "StrongPassword123!",
            "role": "officer",
        },
    )
    assert res2.status_code == 201
    assert res2.json()["role"] == "citizen"


def test_login_success_and_me(client):
    register_citizen(client, "alice@example.com", "Alice", "Pass@12345")
    client.post("/api/v1/auth/logout", headers=csrf_headers(client))

    # Unauthenticated /me must fail
    me_unauth = client.get("/api/v1/auth/me")
    assert me_unauth.status_code == 401

    # Login succeeds
    user = login_user(client, "alice@example.com", "Pass@12345")
    assert user["email"] == "alice@example.com"
    assert user["role"] == "citizen"

    me_auth = client.get("/api/v1/auth/me")
    assert me_auth.status_code == 200
    assert me_auth.json()["email"] == "alice@example.com"


def test_login_wrong_password_generic_error(client):
    register_citizen(client, "bob@example.com", "Bob", "Pass@12345")
    client.post("/api/v1/auth/logout", headers=csrf_headers(client))

    bad_pw = client.post(
        "/api/v1/auth/login",
        json={"email": "bob@example.com", "password": "WrongPassword"},
    )
    assert bad_pw.status_code == 401
    assert bad_pw.json()["detail"] == "Invalid email or password"

    bad_email = client.post(
        "/api/v1/auth/login",
        json={"email": "nonexistent@example.com", "password": "WrongPassword"},
    )
    assert bad_email.status_code == 401
    assert bad_email.json()["detail"] == "Invalid email or password"
