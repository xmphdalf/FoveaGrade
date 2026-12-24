"""Test setup.

By default tests use a throwaway SQLite file so they run anywhere. To run them against
PostgreSQL, set TEST_DATABASE_URL to an empty test database, e.g.
    TEST_DATABASE_URL=postgresql+psycopg://retinasense:retinasense@localhost:5432/retinasense_test
"""

import io
import os
import tempfile
from pathlib import Path

import pytest

_tmp = Path(tempfile.mkdtemp(prefix="retinasense-test-"))
os.environ["DATABASE_URL"] = os.environ.get("TEST_DATABASE_URL", f"sqlite:///{_tmp / 'test.db'}")
os.environ["JWT_SECRET_KEY"] = "test-only-secret-key-not-for-real-use-0123456789"
os.environ["STORAGE_DIR"] = str(_tmp / "storage")
os.environ["AI_BACKEND"] = "stub"
os.environ["MIN_IMAGE_SIDE_PX"] = "224"
os.environ["MAX_UPLOAD_MB"] = "1"

from fastapi.testclient import TestClient  # noqa: E402
from PIL import Image  # noqa: E402
from sqlalchemy import insert  # noqa: E402

from app.db.base import Base  # noqa: E402
from app.db.session import SessionLocal, engine  # noqa: E402
from app.main import app  # noqa: E402
from app.models import Role  # noqa: E402
from app.services.users import create_user  # noqa: E402

PASSWORD = "Passw0rd123"


@pytest.fixture(autouse=True)
def fresh_db():
    Base.metadata.drop_all(engine)
    Base.metadata.create_all(engine)
    with engine.begin() as conn:
        conn.execute(
            insert(Role),
            [{"name": "admin"}, {"name": "user"}, {"name": "radiologist"}],
        )
    yield


@pytest.fixture
def client():
    with TestClient(app) as c:
        yield c


def make_user(role: str, email: str | None = None):
    with SessionLocal() as db:
        return create_user(
            db,
            email=email or f"{role}@example.com",
            full_name=f"Test {role.title()}",
            password=PASSWORD,
            role=role,
        )


def login(client, email: str, password: str = PASSWORD) -> dict:
    r = client.post("/api/auth/login", json={"email": email, "password": password})
    assert r.status_code == 200, r.text
    return {"Authorization": f"Bearer {r.json()['access_token']}"}


@pytest.fixture
def user_headers(client):
    make_user("user")
    return login(client, "user@example.com")


@pytest.fixture
def admin_headers(client):
    make_user("admin")
    return login(client, "admin@example.com")


@pytest.fixture
def radiologist_headers(client):
    make_user("radiologist")
    return login(client, "radiologist@example.com")


def fundus_png(size=(512, 512), color=(150, 60, 30), fmt="PNG") -> bytes:
    img = Image.new("RGB", size, color)
    buf = io.BytesIO()
    img.save(buf, format=fmt)
    return buf.getvalue()
