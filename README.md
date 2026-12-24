# RetinaSense AI

RetinaSense AI is our MCA Capstone Project 1 (GLS University, 2026-27). It is a web app that
takes a retinal fundus photo, grades it for diabetic retinopathy on the usual five-level scale
(no DR, mild, moderate, severe, proliferative), and shows a Grad-CAM heatmap of the parts of the
image the model relied on. Radiologists can then review each result and record their own grade.

It is a student prototype for decision support. It is not a medical device and its output is
not a diagnosis.

## Where things stand

The app is complete end to end: accounts for admins, users and radiologists, image upload and
validation, results with probabilities and Grad-CAM, history, the radiologist review flow, and
the admin dashboard. All automated tests and the Postman collection pass.

What is still missing is a trained model. Until we train one (see [ml/README.md](ml/README.md)),
the backend runs with a placeholder predictor. Its results are marked "Demo output" in the app
and `is_stub: true` in the API, and they mean nothing. We have no accuracy figures yet, and we
will only report numbers that come out of `ml/evaluate.py`.

## Quick start

You need Python 3.11+, Node.js 20+ and PostgreSQL (or Docker for the database).

```bash
cp .env.example .env          # then set POSTGRES_PASSWORD, DATABASE_URL and JWT_SECRET_KEY
docker compose up -d          # PostgreSQL only

cd backend
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
alembic upgrade head
python -m app.scripts.seed_demo          # demo admin, user and radiologist accounts
uvicorn app.main:app --reload

cd ../frontend                            # in a second terminal
npm install
npm run dev                               # http://localhost:5173
```

Windows commands, the Docker-only setup, and fixes for common problems are in
[docs/setup.md](docs/setup.md).

## Repository layout

```
backend/        FastAPI app, database models, migrations, tests
  app/ai/       preprocessing, model loading, Grad-CAM (what runs inside the API)
frontend/       React + TypeScript + Tailwind
ml/             dataset preparation, training, evaluation, Kaggle notebook
postman/        API test collection
docs/           setup, architecture, database, API, AI pipeline, testing, demo plan
```

## Documentation

| Document | Read it when |
| --- | --- |
| [docs/setup.md](docs/setup.md) | setting the project up on your machine |
| [docs/architecture.md](docs/architecture.md) | you want to know how the pieces fit and how auth and file storage work |
| [docs/database.md](docs/database.md) | changing tables or writing queries |
| [docs/api.md](docs/api.md) | working on the frontend or testing endpoints |
| [docs/ai-pipeline.md](docs/ai-pipeline.md) | working on preprocessing, the model or Grad-CAM |
| [ml/README.md](ml/README.md) | training and evaluating the model |
| [docs/testing.md](docs/testing.md) | running tests, or adding new ones |
| [docs/requirements-traceability.md](docs/requirements-traceability.md) | checking an SRD requirement against the code |
| [docs/demo-guide.md](docs/demo-guide.md) | preparing the final demonstration |
| [CONTRIBUTING.md](CONTRIBUTING.md) | before your first commit |

## Team

| Area | Main folders |
| --- | --- |
| AI/ML and model development | `ml/` |
| Computer vision and Grad-CAM | `backend/app/ai/`, `ml/retinasense_ml/transforms.py` |
| Backend and PostgreSQL | `backend/app/`, `backend/alembic/` |
| Frontend | `frontend/src/` |
| Integration, testing, Docker, docs | `backend/tests/`, `postman/`, `docker-compose.yml`, `docs/` |

Everyone should be able to run the whole system, not just their own part.
