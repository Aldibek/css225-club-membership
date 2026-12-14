import jwt
from sqlalchemy import select

from app.core.config import get_settings
from app.models import User


def test_register_success_stores_only_hash(client, db):
    response = client.post(
        "/api/auth/register",
        json={"email": "Aigerim@Example.com", "full_name": "Aigerim", "password": "Secret123"},
    )
    assert response.status_code == 201
    body = response.json()
    assert body["email"] == "aigerim@example.com"  # normalised
    assert body["role"] == "student"
    assert "password" not in body and "password_hash" not in body

    user = db.scalar(select(User).where(User.email == "aigerim@example.com"))
    assert user.password_hash.startswith("$argon2id$")
    assert "Secret123" not in user.password_hash


def test_register_duplicate_email_rejected(client, register):
    register(email="dup@example.com")
    response = client.post(
        "/api/auth/register",
        json={"email": "DUP@example.com", "full_name": "Other", "password": "Secret123"},
    )
    assert response.status_code == 409


def test_register_weak_password_rejected(client):
    response = client.post(
        "/api/auth/register",
        json={"email": "weak@example.com", "full_name": "Weak", "password": "onlyletters"},
    )
    assert response.status_code == 422
    assert response.json()["errors"][0]["field"] == "password"


def test_login_success_returns_token(client, register):
    register(email="login@example.com")
    response = client.post(
        "/api/auth/login", json={"email": "login@example.com", "password": "Secret123"}
    )
    assert response.status_code == 200
    body = response.json()
    assert body["token_type"] == "bearer"
    assert body["user"]["email"] == "login@example.com"

    me = client.get("/api/me", headers={"Authorization": f"Bearer {body['access_token']}"})
    assert me.status_code == 200
    assert me.json()["email"] == "login@example.com"


def test_login_wrong_password_rejected(client, register):
    register(email="login@example.com")
    response = client.post(
        "/api/auth/login", json={"email": "login@example.com", "password": "Wrong1234"}
    )
    assert response.status_code == 401
    unknown = client.post(
        "/api/auth/login", json={"email": "nobody@example.com", "password": "Wrong1234"}
    )
    assert unknown.status_code == 401
    assert unknown.json()["detail"] == response.json()["detail"]  # same message: no enumeration


def test_protected_request_without_token_rejected(client):
    assert client.get("/api/me").status_code == 401
    create = client.post(
        "/api/clubs",
        json={"name": "No Auth", "description": "Should not be created", "category": "other"},
    )
    assert create.status_code == 401


def test_protected_request_with_invalid_token_rejected(client, register):
    user = register(email="forged@example.com")
    forged = jwt.encode(
        {"sub": str(user["id"]), "type": "access"}, "an-attacker-guessed-secret-key-0123456789"
    )
    assert client.get("/api/me", headers={"Authorization": f"Bearer {forged}"}).status_code == 401
    garbage = {"Authorization": "Bearer not-a-jwt"}
    assert client.get("/api/me", headers=garbage).status_code == 401


def test_expired_token_rejected(client, register):
    user = register(email="expired@example.com")
    settings = get_settings()
    expired = jwt.encode(
        {"sub": str(user["id"]), "type": "access", "iat": 1_600_000_000, "exp": 1_600_000_100},
        settings.jwt_secret,
        algorithm=settings.jwt_algorithm,
    )
    assert client.get("/api/me", headers={"Authorization": f"Bearer {expired}"}).status_code == 401
