def test_health(client):
    assert client.get("/api/health").json() == {"status": "ok", "ai_backend": "stub"}


def test_upload_rules_match_settings(client):
    body = client.get("/api/meta/upload").json()
    assert body["max_upload_mb"] == 1  # MAX_UPLOAD_MB in conftest
    assert body["allowed_image_types"] == ["image/jpeg", "image/png"]


def test_classes_in_model_order(client):
    labels = [c["label"] for c in client.get("/api/meta/classes").json()]
    assert labels[0] == "No Diabetic Retinopathy" and len(labels) == 5
