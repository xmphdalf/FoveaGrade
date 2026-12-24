# API

The backend serves interactive docs at http://localhost:8000/docs once it is running. That page
is generated from the code, so it is always current; this file is the short version.

All paths start with `/api`. Protected endpoints need the header
`Authorization: Bearer <access_token>`, where the token comes from `POST /api/auth/login`.

## Auth

| Method and path | Body | Returns |
| --- | --- | --- |
| `POST /auth/register` | `email`, `full_name`, `password`, optional `phone` | the new user (201). The role is always `user`. |
| `POST /auth/login` | `email`, `password` | `access_token`, `expires_at`, `user` |
| `POST /auth/logout` | none | 204. The token stops working. |

Passwords need at least 8 characters, including a letter and a number.

## Profile (any signed-in user)

| Method and path | Body | Returns |
| --- | --- | --- |
| `GET /profile` | | the user |
| `PUT /profile` | `full_name` and/or `phone` | the updated user. Email and role cannot be changed here. |
| `PUT /profile/password` | `current_password`, `new_password` | 204 |

## Predictions

| Method and path | Who | Notes |
| --- | --- | --- |
| `POST /predictions` | user | multipart form, field `file`, JPEG or PNG. Returns the full result (201). |
| `GET /predictions` | anyone signed in | the caller's own history, newest first. `limit`, `offset`. |
| `GET /predictions/{id}` | owner, admin, radiologist | full result: image info, five probabilities, Grad-CAM, model version, reviews |
| `GET /predictions/{id}/image` | owner, admin, radiologist | the uploaded image |
| `GET /predictions/{id}/explanations/{eid}/heatmap` | owner, admin, radiologist | Grad-CAM heatmap PNG |
| `GET /predictions/{id}/explanations/{eid}/overlay` | owner, admin, radiologist | heatmap blended with the photo |

A result looks like this (shortened):

```json
{
  "id": 12,
  "predicted_class": 2,
  "predicted_label": "Moderate Diabetic Retinopathy",
  "confidence": 0.61,
  "is_stub": false,
  "probabilities": [
    { "class_index": 0, "class_label": "No Diabetic Retinopathy", "probability": 0.05 },
    { "class_index": 2, "class_label": "Moderate Diabetic Retinopathy", "probability": 0.61 }
  ],
  "explanations": [
    { "id": 7, "method": "grad-cam", "target_class": 2,
      "overlay_url": "/api/predictions/12/explanations/7/overlay",
      "heatmap_url": "/api/predictions/12/explanations/7/heatmap" }
  ],
  "model_version": { "name": "efficientnet_b0", "version": "1.0.0", "is_stub": false },
  "reviews": [],
  "disclaimer": "RetinaSense AI is an academic prototype and decision-support tool. ..."
}
```

`is_stub: true` means the placeholder predictor produced it, and `explanations` is then empty.

## Admin (admin role)

| Method and path | Notes |
| --- | --- |
| `GET /admin/users` | optional `role` and `search` filters |
| `POST /admin/users` | same body as register plus `role`. Used to create radiologists. |
| `PATCH /admin/users/{id}/status` | `{"is_active": false}` to deactivate. Admins cannot deactivate themselves. |
| `GET /admin/predictions` | every analysis, with the uploader's email |
| `GET /admin/stats` | user counts by role, analysis counts, reviewed and pending |
| `GET /admin/models` | model versions and their test-set metrics |

## Radiologist (radiologist role)

| Method and path | Notes |
| --- | --- |
| `GET /radiologist/reviews?status=pending` | analyses this radiologist has not reviewed. `reviewed` shows their history, `all` shows both. |
| `POST /radiologist/reviews` | `prediction_id`, `image_quality` (`acceptable`, `poor`, `ungradable`), optional `agrees_with_ai`, `final_class` (0-4), `notes` |

## Other

| Method and path | Notes |
| --- | --- |
| `GET /health` | `{"status": "ok", "ai_backend": "stub" or "torch"}` |
| `GET /meta/upload` | the upload size limit and allowed types, used by the upload page |
| `GET /meta/classes` | the five class labels in model order |

## Errors

Errors come back as `{"detail": "message"}`, using the wording from SRD section 20:

| Status | When | Message |
| --- | --- | --- |
| 401 | wrong email or password | Invalid credentials. |
| 401 | missing, invalid, expired or logged-out token | Please log in to continue. |
| 403 | wrong role | You do not have permission to access this resource. |
| 403 | deactivated account | This account has been deactivated. Please contact the administrator. |
| 404 | record does not exist, or belongs to another user | The requested record was not found. |
| 409 | email already registered, or prediction already reviewed by this radiologist | (explains which) |
| 413 | file bigger than `MAX_UPLOAD_MB` | The uploaded image exceeds the maximum allowed size. |
| 415 | not a JPEG or PNG | Unsupported file format. |
| 422 | corrupt image, or smaller than 224 px | Please upload a valid supported retinal fundus image. |
| 422 | invalid request body | Please check the highlighted fields. (plus an `errors` list per field) |
| 503 | the model failed | The image could not be analyzed at this time. Please try again. |
