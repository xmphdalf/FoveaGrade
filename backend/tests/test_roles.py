"""Role-based access (FR-06, SRD 14.3)."""

import pytest

from tests.conftest import login, make_user

ADMIN_ROUTES = [
    ("get", "/api/admin/users"),
    ("get", "/api/admin/predictions"),
    ("get", "/api/admin/stats"),
]
RADIOLOGIST_ROUTES = [("get", "/api/radiologist/reviews")]


@pytest.mark.parametrize("method,path", ADMIN_ROUTES)
def test_admin_routes_reject_other_roles(client, method, path):
    for role in ("user", "radiologist"):
        make_user(role)
        headers = login(client, f"{role}@example.com")
        r = getattr(client, method)(path, headers=headers)
        assert r.status_code == 403
        assert r.json()["detail"] == "You do not have permission to access this resource."


@pytest.mark.parametrize("method,path", RADIOLOGIST_ROUTES)
def test_radiologist_routes_reject_other_roles(client, method, path):
    for role in ("user", "admin"):
        make_user(role)
        headers = login(client, f"{role}@example.com")
        assert getattr(client, method)(path, headers=headers).status_code == 403


def test_only_users_upload_images(client, admin_headers, radiologist_headers):
    from tests.conftest import fundus_png

    files = {"file": ("eye.png", fundus_png(), "image/png")}
    assert client.post("/api/predictions", files=files, headers=admin_headers).status_code == 403
    assert (
        client.post("/api/predictions", files=files, headers=radiologist_headers).status_code == 403
    )


def test_admin_manages_users(client, admin_headers):
    r = client.post(
        "/api/admin/users",
        json={
            "email": "rad@example.com",
            "full_name": "Dr Rad",
            "password": "Passw0rd123",
            "role": "radiologist",
        },
        headers=admin_headers,
    )
    assert r.status_code == 201 and r.json()["role"] == "radiologist"
    listed = client.get("/api/admin/users?role=radiologist", headers=admin_headers).json()
    assert [u["email"] for u in listed] == ["rad@example.com"]
    me = client.get("/api/profile", headers=admin_headers).json()
    r = client.patch(
        f"/api/admin/users/{me['id']}/status", json={"is_active": False}, headers=admin_headers
    )
    assert r.status_code == 400  # cannot lock yourself out
