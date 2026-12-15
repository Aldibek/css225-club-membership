"""Test setup: every test runs against a SEPARATE PostgreSQL database (TEST_DATABASE_URL).

Tables are created once per session and truncated after each test, so tests are isolated.
"""

from collections.abc import Callable, Iterator

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, text
from sqlalchemy.engine import make_url
from sqlalchemy.orm import Session, sessionmaker

from app import models  # noqa: F401  (register tables)
from app.core.config import get_settings
from app.db.base import Base
from app.db.session import get_db
from app.main import app

settings = get_settings()


def _test_database_url() -> str:
    url = settings.test_database_url
    if not url:
        pytest.exit("TEST_DATABASE_URL is not set (see backend/.env.example).", returncode=2)
    if make_url(url).database == make_url(settings.database_url).database:
        pytest.exit("TEST_DATABASE_URL must point to a different database than DATABASE_URL.", 2)
    if "test" not in (make_url(url).database or ""):
        pytest.exit("Refusing to run: the test database name must contain 'test'.", returncode=2)
    return url


engine = create_engine(_test_database_url(), pool_pre_ping=True)
TestingSessionLocal = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)


@pytest.fixture(scope="session", autouse=True)
def create_schema() -> Iterator[None]:
    Base.metadata.drop_all(engine)
    Base.metadata.create_all(engine)
    yield
    Base.metadata.drop_all(engine)


@pytest.fixture(autouse=True)
def clean_tables() -> Iterator[None]:
    yield
    tables = ", ".join(t.name for t in Base.metadata.sorted_tables)
    with engine.begin() as conn:
        conn.execute(text(f"TRUNCATE {tables} RESTART IDENTITY CASCADE"))


@pytest.fixture
def db() -> Iterator[Session]:
    session = TestingSessionLocal()
    try:
        yield session
    finally:
        session.close()


@pytest.fixture
def client() -> Iterator[TestClient]:
    def override_get_db() -> Iterator[Session]:
        session = TestingSessionLocal()
        try:
            yield session
        finally:
            session.close()

    app.dependency_overrides[get_db] = override_get_db
    with TestClient(app) as test_client:
        yield test_client
    app.dependency_overrides.clear()


# ---------- helpers -------------------------------------------------------------------------

PASSWORD = "Secret123"


@pytest.fixture
def register(client: TestClient) -> Callable[..., dict]:
    def _register(email: str = "student@example.com", full_name: str = "Test Student") -> dict:
        response = client.post(
            "/api/auth/register",
            json={"email": email, "full_name": full_name, "password": PASSWORD},
        )
        assert response.status_code == 201, response.text
        return response.json()

    return _register


@pytest.fixture
def login(client: TestClient) -> Callable[[str], dict[str, str]]:
    def _login(email: str) -> dict[str, str]:
        response = client.post("/api/auth/login", json={"email": email, "password": PASSWORD})
        assert response.status_code == 200, response.text
        return {"Authorization": f"Bearer {response.json()['access_token']}"}

    return _login


@pytest.fixture
def user_factory(register, login) -> Callable[[str], dict[str, str]]:
    """Register + log in a user, return auth headers."""

    def _make(name: str) -> dict[str, str]:
        email = f"{name.lower()}@example.com"
        register(email=email, full_name=name.title())
        return login(email)

    return _make


@pytest.fixture
def make_club(client: TestClient) -> Callable[..., dict]:
    def _make(headers: dict[str, str], name: str = "Chess Club", **overrides) -> dict:
        payload = {
            "name": name,
            "description": "We play chess every Friday evening.",
            "category": "research",
            **overrides,
        }
        response = client.post("/api/clubs", json=payload, headers=headers)
        assert response.status_code == 201, response.text
        return response.json()

    return _make


@pytest.fixture
def leader(user_factory) -> dict[str, str]:
    return user_factory("Leader")


@pytest.fixture
def student(user_factory) -> dict[str, str]:
    return user_factory("Student")


@pytest.fixture
def club(leader, make_club) -> dict:
    return make_club(leader)
