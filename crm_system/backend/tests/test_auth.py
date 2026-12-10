"""Auth tests: register, login, protected endpoints, role checks."""
import pytest


def test_login_success(client):
    resp = client.post("/api/auth/login", json={"username": "admin", "password": "admin123"})
    assert resp.status_code == 200
    data = resp.json()
    assert "access_token" in data
    assert data["token_type"] == "bearer"
    assert data["user"]["username"] == "admin"
    assert data["user"]["role"] == "admin"


def test_login_wrong_password(client):
    resp = client.post("/api/auth/login", json={"username": "admin", "password": "wrong"})
    assert resp.status_code == 401


def test_login_nonexistent_user(client):
    resp = client.post("/api/auth/login", json={"username": "nobody", "password": "x"})
    assert resp.status_code == 401


def test_register(client):
    resp = client.post("/api/auth/register", json={
        "username": "newuser", "email": "new@crm.local",
        "password": "newpass", "role": "sales",
    })
    assert resp.status_code == 201
    data = resp.json()
    assert data["username"] == "newuser"
    assert data["role"] == "sales"


def test_register_duplicate_username(client):
    resp = client.post("/api/auth/register", json={
        "username": "admin", "email": "admin2@crm.local", "password": "x",
    })
    assert resp.status_code == 400


def test_register_invalid_role(client):
    resp = client.post("/api/auth/register", json={
        "username": "badrole", "email": "bad@crm.local",
        "password": "x", "role": "superadmin",
    })
    assert resp.status_code == 400


def test_me_authenticated(client, auth_headers):
    resp = client.get("/api/auth/me", headers=auth_headers)
    assert resp.status_code == 200
    assert resp.json()["username"] == "admin"


def test_me_unauthenticated(client):
    resp = client.get("/api/auth/me")
    assert resp.status_code == 401


def test_list_users(client, auth_headers):
    resp = client.get("/api/auth/users", headers=auth_headers)
    assert resp.status_code == 200
    assert any(u["username"] == "admin" for u in resp.json())


def test_new_user_can_login(client):
    # Register then login
    client.post("/api/auth/register", json={
        "username": "login_test", "email": "login@crm.local",
        "password": "testpass", "role": "support",
    })
    resp = client.post("/api/auth/login", json={
        "username": "login_test", "password": "testpass",
    })
    assert resp.status_code == 200
    assert resp.json()["user"]["role"] == "support"
