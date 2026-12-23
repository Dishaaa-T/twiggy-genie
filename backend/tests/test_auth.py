from datetime import datetime, timezone
from decimal import Decimal
from uuid import uuid4

from fastapi.testclient import TestClient

from app.config import settings
from app.database import get_db
from app.main import app
from app.models import AppUser
from app.services.auth import (
    create_access_token,
    decode_access_token,
    hash_password,
    verify_password,
)


def test_password_hash_and_verify():
    password_hash = hash_password("correct horse battery staple")

    assert password_hash != "correct horse battery staple"
    assert verify_password("correct horse battery staple", password_hash)
    assert not verify_password("wrong password", password_hash)


def test_access_token_round_trip(monkeypatch):
    monkeypatch.setattr(
        settings,
        "jwt_secret_key",
        "test-only-secret-key-at-least-32",
    )
    user_id = uuid4()

    token = create_access_token(user_id)

    assert decode_access_token(token) == user_id


def test_eval_token_response_is_exact(monkeypatch):
    monkeypatch.setattr(
        settings,
        "jwt_secret_key",
        "test-only-secret-key-at-least-32",
    )

    class FakeSession:
        def add(self, user):
            self.user = user

        def commit(self):
            return None

        def refresh(self, user):
            now = datetime.now(timezone.utc)
            user.created_at = now
            user.updated_at = now
            user.default_budget = Decimal("500")

    app.dependency_overrides[get_db] = lambda: FakeSession()
    client = TestClient(app)

    try:
        response = client.post(
            "/api/eval/token",
            json={
                "diet": "veg",
                "allergens": ["Peanuts"],
                "city": "Pune",
                "budget": 500,
            },
        )
    finally:
        app.dependency_overrides.clear()

    assert response.status_code == 200
    assert set(response.json()) == {"token"}
    assert decode_access_token(response.json()["token"]) is not None


def test_eval_user_profile_is_normalized(monkeypatch):
    monkeypatch.setattr(
        settings,
        "jwt_secret_key",
        "test-only-secret-key-at-least-32",
    )

    class FakeSession:
        def add(self, user):
            self.user = user

        def commit(self):
            return None

        def refresh(self, user):
            now = datetime.now(timezone.utc)
            user.created_at = now
            user.updated_at = now

    session = FakeSession()
    from app.services.auth import create_eval_user

    user = create_eval_user(
        session,
        diet="veg",
        allergens=["Peanuts", "GLUTEN"],
        city="Pune",
        budget=500,
    )

    assert isinstance(user, AppUser)
    assert user.diet == "veg"
    assert user.allergens == ["peanuts", "gluten"]
    assert user.city == "Pune"
