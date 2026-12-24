# Requirements traceability

Where each functional requirement from the SRD is implemented and tested. Paths are relative to
`backend/` or `frontend/src/` as indicated.

## Functional requirements

| FR | Requirement | Backend | Frontend | Tests |
| --- | --- | --- | --- | --- |
| 01 | User registration | `POST /api/auth/register` (`api/routes/auth.py`) | `pages/RegisterPage.tsx` | `test_auth.py` register tests |
| 02 | User login | `POST /api/auth/login` | `pages/LoginPage.tsx` | `test_login_success_and_failure` |
| 03 | Admin login | same endpoint; the role is in the token | redirects to `/admin` | `test_each_role_can_log_in` |
| 04 | Radiologist login | same endpoint | redirects to `/radiologist` | `test_each_role_can_log_in` |
| 05 | Logout | `POST /api/auth/logout`, `revoked_tokens` table | Log out button in `components/Layout.tsx` | `test_logout_revokes_token` |
| 06 | Role-based access | `require_roles()` in `api/deps.py` | `auth/ProtectedRoute.tsx` | `test_roles.py`, Postman 403 cases |
| 07 | User dashboard | | `pages/user/UserDashboard.tsx` | manual |
| 08 | Upload retinal image | `POST /api/predictions` | `pages/user/NewAnalysisPage.tsx` | `test_upload_returns_stub_prediction` |
| 09 | Image validation | `validate_image_bytes()` in `ai/preprocessing.py` | type and size checked before upload | `test_image_validation` |
| 10 | Image preview | | preview in `NewAnalysisPage.tsx` | manual |
| 11 | Start analysis | | "Start analysis" button | manual |
| 12 | Display prediction | `GET /api/predictions/{id}` | `components/PredictionView.tsx` | detail tests |
| 13 | Display class probabilities | `class_probabilities` table | `components/ProbabilityBars.tsx` | five probabilities summing to 1 asserted |
| 14 | Display Grad-CAM | `ai/gradcam.py`, explanation image routes | overlay/heatmap switch in `PredictionView.tsx` | `test_gradcam_outputs`, `test_api_stores_and_serves_gradcam` |
| 15 | Prediction history | `GET /api/predictions` (own records only) | history table on the dashboard | `test_history_and_detail_are_private` |
| 16 | View previous result | `GET /api/predictions/{id}` | `pages/user/PredictionPage.tsx` | same |
| 17 | Profile management | `GET/PUT /api/profile`, `PUT /api/profile/password` | `pages/ProfilePage.tsx` | `test_profile.py` |
| 18 | Admin dashboard | `GET /api/admin/stats` | `pages/admin/AdminDashboard.tsx` | `test_admin_monitoring_and_stats` |
| 19 | User management | `GET/POST /api/admin/users` | Users tab, "Add an account" form | `test_admin_manages_users` |
| 20 | Activation / deactivation | `PATCH /api/admin/users/{id}/status` | Activate / Deactivate buttons | `test_deactivated_user_cannot_log_in_or_use_token` |
| 21 | Prediction monitoring | `GET /api/admin/predictions` | Predictions tab | `test_admin_monitoring_and_stats` |
| 22 | System statistics | `GET /api/admin/stats` | stat tiles | same |
| 23 | Model information | `GET /api/admin/models`, `model_versions` table | Model info tab | `test_api_stores_and_serves_gradcam` |
| 24 | Radiologist dashboard | `GET /api/radiologist/reviews` | `pages/radiologist/RadiologistDashboard.tsx` | `test_radiologist_review_flow` |
| 25 | Image verification | `image_quality` field on the review | step 1 of the review form | same |
| 26 | Review AI prediction | `GET /api/predictions/{id}` (radiologists can read all) | `pages/radiologist/ReviewPage.tsx` | same |
| 27 | Review Grad-CAM | explanation image routes | same view as the user's result | same |
| 28 | Submit assessment | `POST /api/radiologist/reviews` | review form | same, plus `test_review_validation` |
| 29 | Store review | `radiologist_reviews`: reviewer, time, quality, final grade, notes | shown on the result for everyone who can see it | same |

## Non-functional requirements

| SRD | How it is met |
| --- | --- |
| 14.1 Usability | one main action per page, upload with preview, Grad-CAM beside the original, error messages from SRD section 20 |
| 14.2 Performance | validation before any model work, model loaded once at startup, inference time stored per prediction and measured in `evaluate.py` |
| 14.3 Security | see the Security section of [architecture.md](architecture.md) |
| 14.4 Reliability | failed analyses roll back and delete their files (`test_failed_analysis_leaves_no_files`); missing files return 404 instead of crashing |
| 14.5 Maintainability | separate `frontend/`, `backend/`, `ml/`; settings in `.env`; lint and format checks in CI |
| 14.6 Compatibility | plain React and Tailwind with no browser-specific features; still to be checked by hand in Chrome, Edge and Firefox at laptop and desktop sizes |

## Success criteria (SRD section 29)

| # | Criterion | Status |
| --- | --- | --- |
| 1 | Secure login | done |
| 2 | Valid image can be uploaded | done |
| 3 | Image validated and preprocessed | done |
| 4 | Trained model gives a five-class prediction | code done; needs the trained model |
| 5 | Class probabilities displayed | done |
| 6 | Grad-CAM generated | done; meaningful once the trained model is in place |
| 7 | Result stored and in history | done |
| 8 | Radiologist reviews and submits | done |
| 9 | Admin manages users and monitors records | done |
| 10 | Reliable during the demo | to confirm in a rehearsal |
| 11 | Real evaluation results documented | needs training and `evaluate.py` |
