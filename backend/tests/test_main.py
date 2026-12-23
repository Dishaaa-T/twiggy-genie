from fastapi.testclient import TestClient
from sqlalchemy.exc import SQLAlchemyError

from app.database import get_db
from app.main import app


client = TestClient(app)


def test_home():
    response = client.get("/")

    assert response.status_code == 200
    assert response.json() == {"message": "Welcome to Twiggy Genie!"}


def test_health():
    response = client.get("/health")

    assert response.status_code == 200
    assert response.json() == {"status": "healthy"}


def test_db_check_success():
    class FakeSession:
        def execute(self, _statement):
            return None

    app.dependency_overrides[get_db] = lambda: FakeSession()

    try:
        response = client.get("/db-check")
    finally:
        app.dependency_overrides.clear()

    assert response.status_code == 200
    assert response.json() == {
        "status": "healthy",
        "database": "connected",
    }


def test_db_check_failure():
    class FailingSession:
        def execute(self, _statement):
            raise SQLAlchemyError("connection failed")

    app.dependency_overrides[get_db] = lambda: FailingSession()

    try:
        response = client.get("/db-check")
    finally:
        app.dependency_overrides.clear()

    assert response.status_code == 503
    assert response.json() == {"detail": "Database connection failed"}
