from tests.conftest import PASSWORD


def test_view_and_update_profile(client, user_headers):
    r = client.put(
        "/api/profile",
        json={"full_name": "Updated Name", "phone": "9876543210"},
        headers=user_headers,
    )
    assert r.status_code == 200
    assert r.json()["full_name"] == "Updated Name"
    assert r.json()["phone"] == "9876543210"
    assert client.get("/api/profile", headers=user_headers).json()["full_name"] == "Updated Name"


def test_profile_cannot_change_role_or_email(client, user_headers):
    r = client.put(
        "/api/profile", json={"role": "admin", "email": "evil@example.com"}, headers=user_headers
    )
    assert r.status_code == 200
    assert r.json()["role"] == "user"
    assert r.json()["email"] == "user@example.com"


def test_change_password(client, user_headers):
    r = client.put(
        "/api/profile/password",
        json={"current_password": "Wrong1234", "new_password": "NewPassw0rd"},
        headers=user_headers,
    )
    assert r.status_code == 400
    r = client.put(
        "/api/profile/password",
        json={"current_password": PASSWORD, "new_password": "NewPassw0rd"},
        headers=user_headers,
    )
    assert r.status_code == 204
    ok = client.post(
        "/api/auth/login", json={"email": "user@example.com", "password": "NewPassw0rd"}
    )
    assert ok.status_code == 200
