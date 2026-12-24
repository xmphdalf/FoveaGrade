from tests.conftest import fundus_png, login, make_user


def upload(client, headers, data=None, name="eye.png", mime="image/png"):
    return client.post(
        "/api/predictions",
        files={"file": (name, data if data is not None else fundus_png(), mime)},
        headers=headers,
    )


def test_upload_returns_stub_prediction(client, user_headers):
    r = upload(client, user_headers)
    assert r.status_code == 201, r.text
    body = r.json()
    assert body["is_stub"] is True
    assert body["model_version"]["is_stub"] is True
    assert len(body["probabilities"]) == 5
    assert abs(sum(p["probability"] for p in body["probabilities"]) - 1) < 1e-5
    assert 0 <= body["predicted_class"] <= 4
    assert body["predicted_label"] == body["probabilities"][body["predicted_class"]]["class_label"]
    assert body["explanations"] == []  # the stub has no network, so no Grad-CAM
    assert "does not replace professional medical diagnosis" in body["disclaimer"]


def test_stub_is_deterministic_per_image(client, user_headers):
    a = upload(client, user_headers).json()
    b = upload(client, user_headers).json()
    assert [p["probability"] for p in a["probabilities"]] == [
        p["probability"] for p in b["probabilities"]
    ]


def test_image_validation(client, user_headers):
    r = upload(client, user_headers, data=b"not an image")
    assert r.status_code == 422
    assert r.json()["detail"] == "Please upload a valid supported retinal fundus image."

    r = upload(client, user_headers, data=b"GIF89a", name="x.gif", mime="image/gif")
    assert r.status_code == 415
    assert r.json()["detail"] == "Unsupported file format."

    gif_as_png = fundus_png(fmt="GIF")
    assert upload(client, user_headers, data=gif_as_png).status_code == 415

    tiny = fundus_png(size=(64, 64))
    assert upload(client, user_headers, data=tiny).status_code == 422

    import os

    big = os.urandom(1024 * 1024 + 10)  # MAX_UPLOAD_MB=1 in tests
    r = upload(client, user_headers, data=big)
    assert r.status_code == 413
    assert r.json()["detail"] == "The uploaded image exceeds the maximum allowed size."


def test_history_and_detail_are_private(client, user_headers):
    created = upload(client, user_headers).json()
    history = client.get("/api/predictions", headers=user_headers).json()
    assert [p["id"] for p in history] == [created["id"]]
    assert client.get(f"/api/predictions/{created['id']}", headers=user_headers).status_code == 200
    img = client.get(f"/api/predictions/{created['id']}/image", headers=user_headers)
    assert img.status_code == 200 and img.headers["content-type"] == "image/png"

    make_user("user", "other@example.com")
    other = login(client, "other@example.com")
    assert client.get("/api/predictions", headers=other).json() == []
    assert client.get(f"/api/predictions/{created['id']}", headers=other).status_code == 404
    assert client.get(f"/api/predictions/{created['id']}/image", headers=other).status_code == 404
    assert client.get(f"/api/predictions/{created['id']}/image").status_code == 401


def test_admin_monitoring_and_stats(client, user_headers, admin_headers):
    upload(client, user_headers)
    monitored = client.get("/api/admin/predictions", headers=admin_headers).json()
    assert len(monitored) == 1 and monitored[0]["user_email"] == "user@example.com"
    stats = client.get("/api/admin/stats", headers=admin_headers).json()
    assert stats["total_predictions"] == 1
    assert stats["pending_reviews"] == 1
    assert stats["users_by_role"]["user"] == 1
    models = client.get("/api/admin/models", headers=admin_headers).json()
    assert models[0]["is_stub"] is True


def test_radiologist_review_flow(client, user_headers, radiologist_headers):
    pid = upload(client, user_headers).json()["id"]
    queue = client.get("/api/radiologist/reviews", headers=radiologist_headers).json()
    assert [p["id"] for p in queue] == [pid]
    assert client.get(f"/api/predictions/{pid}", headers=radiologist_headers).status_code == 200

    review = {
        "prediction_id": pid,
        "image_quality": "acceptable",
        "agrees_with_ai": False,
        "final_class": 2,
        "notes": "Moderate NPDR",
    }
    r = client.post("/api/radiologist/reviews", json=review, headers=radiologist_headers)
    assert r.status_code == 201, r.text
    stored = r.json()["reviews"][0]
    assert stored["final_label"] == "Moderate Diabetic Retinopathy"
    assert stored["reviewer_name"] == "Test Radiologist"
    assert stored["reviewed_at"]

    assert (
        client.post(
            "/api/radiologist/reviews", json=review, headers=radiologist_headers
        ).status_code
        == 409
    )
    assert client.get("/api/radiologist/reviews", headers=radiologist_headers).json() == []
    done = client.get(
        "/api/radiologist/reviews?status=reviewed", headers=radiologist_headers
    ).json()
    assert done[0]["reviewed"] is True

    # the owner sees the review on their result
    owner_view = client.get(f"/api/predictions/{pid}", headers=user_headers).json()
    assert owner_view["reviews"][0]["final_class"] == 2


def test_review_validation(client, radiologist_headers):
    bad = {"prediction_id": 999, "image_quality": "acceptable"}
    assert (
        client.post("/api/radiologist/reviews", json=bad, headers=radiologist_headers).status_code
        == 404
    )
    bad = {"prediction_id": 1, "image_quality": "great", "final_class": 9}
    assert (
        client.post("/api/radiologist/reviews", json=bad, headers=radiologist_headers).status_code
        == 422
    )
