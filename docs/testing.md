# Testing

## What to run

| Suite | Command | Count |
| --- | --- | --- |
| Backend | `cd backend && pytest` | 41 tests |
| Model code | `cd ml && python -m pytest tests` | 4 tests (one runs the scripts end to end, about a minute) |
| API (Postman) | see below | 30 requests, 46 checks |
| Frontend | `cd frontend && npm run build` | type check and production build |
| Lint and format | `ruff check backend ml`, `ruff format --check backend ml`, `cd frontend && npm run format:check` | |

Backend tests use a temporary SQLite database, so they need no setup. To run them against
PostgreSQL, which is what CI does, create an empty `retinasense_test` database and run:

```bash
TEST_DATABASE_URL=postgresql+psycopg://retinasense:<password>@localhost:5432/retinasense_test pytest
```

Six backend tests cover the real-model path (TorchPredictor, Grad-CAM, cleanup after a model
failure). They use a randomly initialised network, so they check the wiring, not accuracy. They
are skipped unless `requirements-ai.txt` is installed.

The GitHub Actions workflow in `.github/workflows/ci.yml` runs the lint checks, the backend
tests on PostgreSQL, the migration up and down, and the frontend build on every push and pull
request.

## Where each SRD section 19 item is tested

### 19.1 Functional

| Area | Automated | Check by hand in the browser |
| --- | --- | --- |
| Registration | `test_auth.py`: register, duplicate email, weak password, role cannot be chosen | field errors appear under the right field |
| Login and logout | `test_auth.py`: each role, wrong password, deactivated account, token dead after logout | each role lands on its own dashboard |
| Role-based access | `test_roles.py`, Postman 403 cases | typing `/admin` as a user sends you back to your dashboard |
| Upload and validation | `test_predictions.py::test_image_validation`: not an image, GIF, GIF renamed to .png, too small, too large | preview appears before submitting; a PDF gives a clear error |
| Prediction and result | `test_upload_returns_stub_prediction`, `test_api_stores_and_serves_gradcam` | grade, confidence, five bars, overlay/heatmap switch |
| History | `test_history_and_detail_are_private` | a new analysis appears at the top of the dashboard |
| Admin | `test_roles.py::test_admin_manages_users`, `test_admin_monitoring_and_stats` | create a radiologist, deactivate and reactivate someone, stats change |
| Radiologist review | `test_radiologist_review_flow`, `test_review_validation` | after submitting, the item leaves "To review" and the review shows on the user's result |

### 19.2 Model

Done by `ml/evaluate.py` once the model is trained: accuracy, per-class precision, recall and
F1, kappa, confusion matrix, referable-DR sensitivity and specificity, inference time. The
numbers go in the report exactly as it prints them.

### 19.3 API (Postman)

Import `postman/RetinaSense_AI.postman_collection.json`. In the collection variables, set
`demoPassword` to the password you gave `seed_demo`, and `baseUrl` to `http://localhost:8000`
(local) or `http://localhost:8080` (Docker). Run the whole collection in order with the
Collection Runner. The two upload requests use `sample_fundus_synthetic.png` and
`not_an_image.txt` from the same folder; if Postman cannot find them, pick them again in those
requests' Body tab.

From the command line:

```bash
cd postman
npx newman run RetinaSense_AI.postman_collection.json --env-var demoPassword=<password> --working-dir .
```

| SRD case | Requests in the collection |
| --- | --- |
| Successful requests | register, login, profile, upload, history, detail, image, admin pages, review |
| Invalid requests | duplicate email (409), duplicate review (409), invalid review values (422) |
| Authentication failures | wrong password (401), no token (401), token used after logout (401) |
| Unauthorized access | user and radiologist on admin routes, user on the radiologist route (403) |
| Missing fields | register without required fields (422), upload without a file (422) |
| Invalid image uploads | text file (415). Corrupt, tiny and oversized images are covered by pytest. |

The collection registers a new user each time it runs, so it can be run repeatedly.

### 19.4 Integration

The whole chain was run with the Docker setup: frontend's nginx, backend, PostgreSQL and file
storage, with the Postman collection sent through nginx at port 8080. All 46 checks passed.
The real-model path (upload, prediction, Grad-CAM stored and served back) was also run against
a live backend with a practice model.

Still to do before the demo: the browser checks in the table above, and one more upload test
with the real trained model.

## Adding tests

Backend tests use the fixtures in `backend/tests/conftest.py`: `client`, and `user_headers`,
`admin_headers`, `radiologist_headers` for a logged-in account of each role. `fundus_png()`
makes a valid test image. A new endpoint should get at least one test for the normal case and
one for a user who should not be allowed to call it.
