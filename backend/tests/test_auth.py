from tests.conftest import PASSWORD, login, make_user


def test_register_creates_regular_user(client):
    r = client.post(
        "/api/auth/register",
        json={"email": "New@Example.com", "full_name": "New Person", "password": PASSWORD},
    )
    assert r.status_code == 201
    body = r.json()
    assert body["role"] == "user"
    assert body["email"] == "new@example.com"
    assert "password" not in body and "password_hash" not in body


def test_register_rejects_duplicate_and_weak_password(client):
    payload = {"email": "a@example.com", "full_name": "A Person", "password": PASSWORD}
    assert client.post("/api/auth/register", json=payload).status_code == 201
    assert client.post("/api/auth/register", json=payload).status_code == 409
    weak = {**payload, "email": "b@example.com", "password": "short"}
    r = client.post("/api/auth/register", json=weak)
    assert r.status_code == 422
    assert "short" not in r.text  # submitted values are not echoed back


def test_register_ignores_role_field(client):
    r = client.post(
        "/api/auth/register",
        json={
            "email": "x@example.com",
            "full_name": "X Person",
            "password": PASSWORD,
            "role": "admin",
        },
    )
    assert r.status_code == 201
    assert r.json()["role"] == "user"


def test_password_is_hashed(client):
    from app.db.session import SessionLocal
    from app.models import User

    make_user("user")
    with SessionLocal() as db:
        stored = db.query(User).one().password_hash
    assert stored != PASSWORD and stored.startswith("$2")


def test_login_success_and_failure(client):
    make_user("user")
    ok = client.post("/api/auth/login", json={"email": "user@example.com", "password": PASSWORD})
    assert ok.status_code == 200
    assert ok.json()["user"]["role"] == "user"
    bad = client.post(
        "/api/auth/login", json={"email": "user@example.com", "password": "Wrong1234"}
    )
    assert bad.status_code == 401
    assert bad.json()["detail"] == "Invalid credentials."
    unknown = client.post(
        "/api/auth/login", json={"email": "nobody@example.com", "password": PASSWORD}
    )
    assert unknown.status_code == 401


def test_each_role_can_log_in(client):
    for role in ("admin", "user", "radiologist"):
        make_user(role)
        headers = login(client, f"{role}@example.com")
        assert client.get("/api/profile", headers=headers).json()["role"] == role


def test_logout_revokes_token(client, user_headers):
    assert client.get("/api/profile", headers=user_headers).status_code == 200
    assert client.post("/api/auth/logout", headers=user_headers).status_code == 204
    assert client.get("/api/profile", headers=user_headers).status_code == 401


def test_protected_route_requires_token(client):
    assert client.get("/api/profile").status_code == 401
    bad = {"Authorization": "Bearer not-a-token"}
    assert client.get("/api/profile", headers=bad).status_code == 401


def test_deactivated_user_cannot_log_in_or_use_token(client, admin_headers):
    user = make_user("user")
    headers = login(client, "user@example.com")
    r = client.patch(
        f"/api/admin/users/{user.id}/status", json={"is_active": False}, headers=admin_headers
    )
    assert r.status_code == 200
    assert client.get("/api/profile", headers=headers).status_code == 403
    r = client.post("/api/auth/login", json={"email": "user@example.com", "password": PASSWORD})
    assert r.status_code == 403


def test_logout_clears_expired_revocations(client, user_headers):
    from datetime import datetime, timedelta, timezone

    from app.db.session import SessionLocal
    from app.models import RevokedToken

    with SessionLocal() as db:
        old = datetime.now(timezone.utc) - timedelta(days=1)
        db.add(RevokedToken(jti="old-token", expires_at=old))
        db.commit()
    assert client.post("/api/auth/logout", headers=user_headers).status_code == 204
    with SessionLocal() as db:
        assert db.get(RevokedToken, "old-token") is None
        assert db.query(RevokedToken).count() == 1
