import jwt
import pytest
from fastapi.testclient import TestClient

from server import app, create_token


client = TestClient(app)


def login(username: str, password: str):
    return client.post("/login", json={"username": username, "password": password})


def bearer(token: str):
    return {"Authorization": f"Bearer {token}"}


def test_register_and_login_new_user():
    username = "charlie"

    registered = client.post("/register", json={
        "username": username,
        "password": "charlie123",
        "role": "viewer",
    })

    assert registered.status_code == 201
    assert registered.json()["username"] == username

    response = login(username, "charlie123")
    assert response.status_code == 200
    assert "access_token" in response.json()


def test_register_duplicate_user():
    response = client.post("/register", json={
        "username": "alice",
        "password": "alice456",
        "role": "viewer",
    })
    assert response.status_code == 409
    assert response.json() == {"detail": "Username already exists"}


def test_login_ok():
    response = login("alice", "alice123")
    assert response.status_code == 200
    assert response.json()["token_type"] == "bearer"
    assert "access_token" in response.json()


def test_login_ko():
    response = login("alice", "wrong")
    assert response.status_code == 401
    assert response.json() == {"detail": "Invalid credentials"}


def test_profile_with_valid_token():
    token = login("alice", "alice123").json()["access_token"]
    response = client.get("/profile", headers=bearer(token))
    assert response.status_code == 200
    assert response.json() == {"user": "alice", "role": "analyst"}


def test_profile_without_token():
    response = client.get("/profile")
    assert response.status_code == 401
    assert response.json() == {"detail": "Missing Bearer token"}


def test_expired_token():
    token = create_token("alice", "analyst", expires_seconds=-1)
    response = client.get("/profile", headers=bearer(token))
    assert response.status_code == 401
    assert response.json() == {"detail": "Token expired"}


def test_tampered_token():
    token = login("bob", "bob123").json()["access_token"]
    header, payload, signature = token.split(".")

    import base64
    import json

    padding = "=" * (-len(payload) % 4)
    data = json.loads(base64.urlsafe_b64decode(payload + padding).decode())
    data["role"] = "admin"
    changed = json.dumps(data, separators=(",", ":")).encode()
    changed_payload = base64.urlsafe_b64encode(changed).rstrip(b"=").decode()
    tampered = f"{header}.{changed_payload}.{signature}"

    response = client.get("/reports", headers=bearer(tampered))
    assert response.status_code == 401
    assert response.json() == {"detail": "Invalid token"}


def test_alice_reports():
    token = login("alice", "alice123").json()["access_token"]
    response = client.get("/reports", headers=bearer(token))
    assert response.status_code == 200
    assert response.json()["requested_by"] == "alice"


def test_bob_reports_forbidden():
    token = login("bob", "bob123").json()["access_token"]
    response = client.get("/reports", headers=bearer(token))
    assert response.status_code == 403
    assert response.json() == {"detail": "Forbidden"}
