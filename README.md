# FoveaGrade

FoveaGrade is a web app that takes a retinal fundus photo, grades it for diabetic
retinopathy on the usual five-level scale (no DR, mild, moderate, severe, proliferative), and
shows a Grad-CAM heatmap of the parts of the image the model relied on. Radiologists can then
review each result and record their own grade.

It is a prototype for decision support. It is not a medical device and its output is not a
diagnosis.

## Where things stand

The app is complete end to end: accounts for admins, users and radiologists, image upload and
validation, results with probabilities and Grad-CAM, history, the radiologist review flow, and
the admin dashboard. All automated tests and the Postman collection pass.

The grading model is an EfficientNet-B3 trained on APTOS 2019. The weights are not in the
repository, so a fresh checkout runs with a placeholder predictor: its results are marked "Demo
output" in the app and `is_stub: true` in the API, and they mean nothing. To use a real model,
train it with [ml/README.md](ml/README.md) and connect it as described in
[docs/setup.md](docs/setup.md).

## Results

EfficientNet-B3, scored once on 526 held-out APTOS 2019 images:

| Metric | Value |
| --- | --- |
| Quadratic weighted kappa | 0.913 |
| Accuracy | 83.8% |
| Macro F1 | 0.710 |
| Referable DR (grade 2 or above) | sensitivity 85.4%, specificity 95.3% |

| Grade | Images | Precision | Recall | F1 |
| --- | --- | --- | --- | --- |
| No DR | 270 | 0.985 | 0.974 | 0.980 |
| Mild | 51 | 0.507 | 0.686 | 0.583 |
| Moderate | 138 | 0.752 | 0.768 | 0.760 |
| Severe | 26 | 0.688 | 0.423 | 0.524 |
| Proliferative | 41 | 0.788 | 0.634 | 0.703 |

![Confusion matrix on the test split](ml/results/aptos_efficientnet_b3/confusion_matrix.png)

The model is weakest on severe cases, which are rare in the training data, and it misses about
15% of the cases that should be referred. It has not been tested on images from other hospitals
or cameras, where results are usually worse. How it was trained and compared is in
[docs/ai-pipeline.md](docs/ai-pipeline.md#results).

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
docs/           setup, architecture, database, API, AI pipeline, testing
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
