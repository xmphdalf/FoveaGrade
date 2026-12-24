# Setup

There are two ways to run the project. For day-to-day work, run the backend and frontend on
your machine and only the database in Docker (or a local PostgreSQL). For a quick demo, or if you
just want to see it working, run everything in Docker.

## 1. Configuration

Copy the example file and fill in three values:

```bash
cp .env.example .env
```

- `POSTGRES_PASSWORD`: any password for the local database.
- `DATABASE_URL`: put the same password in it.
- `JWT_SECRET_KEY`: a random string of at least 32 characters. Generate one with
  `python -c "import secrets; print(secrets.token_urlsafe(48))"`.

The backend reads `.env` from the repository root or from `backend/.env`. Never commit it;
it is already in `.gitignore`.

## 2. Database

With Docker:

```bash
docker compose up -d
```

This starts PostgreSQL 16 on port 5432 and keeps the data in a Docker volume.

Without Docker, install PostgreSQL 14 or newer and create the user and database:

```sql
CREATE USER retinasense WITH PASSWORD 'your-password';
CREATE DATABASE retinasense OWNER retinasense;
```

## 3. Backend

macOS / Linux:

```bash
cd backend
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

Windows (PowerShell):

```powershell
cd backend
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

Then, on any system:

```bash
alembic upgrade head                      # creates the tables and the three roles
python -m app.scripts.seed_demo           # optional: demo accounts, asks for a password
uvicorn app.main:app --reload --port 8000
```

The API is now at http://localhost:8000 and its interactive docs at http://localhost:8000/docs.

To create a real admin account instead of (or as well as) the demo ones:

```bash
python -m app.scripts.create_user --role admin --email you@example.com --name "Your Name"
```

Radiologist accounts are created by an admin from the Admin dashboard. Public registration
always creates a normal user.

## 4. Frontend

In a second terminal:

```bash
cd frontend
npm install
npm run dev
```

Open http://localhost:5173. During development Vite forwards every `/api` request to the
backend on port 8000, so you do not need to configure CORS.

## 5. Using a trained model

The backend runs with a placeholder predictor until you give it a model. Once `ml/train.py`
and `ml/evaluate.py` have produced `best.pt` and `model_card.json`:

```bash
cd backend
pip install -r requirements-ai.txt        # PyTorch, torchvision, OpenCV
```

In `.env`:

```
AI_BACKEND=torch
MODEL_WEIGHTS_PATH=../ml/models/run1/best.pt
```

Keep `model_card.json` in the same folder as `best.pt`. Restart the backend. It loads the
model at startup, so a wrong path shows up immediately in the terminal.

The PyPI build of PyTorch includes GPU libraries and is large. The CPU-only build is enough
for the web app; https://pytorch.org shows the command for your system.

## Running everything in Docker

With `.env` filled in:

```bash
docker compose --profile app up -d --build
docker compose exec backend python -m app.scripts.seed_demo
```

Open http://localhost:8080. The backend applies migrations every time it starts. Uploaded
images are kept in the `storage` volume.

For a trained model in Docker, set `INSTALL_AI=true` and `AI_BACKEND=torch` in `.env`, copy
`best.pt` and `model_card.json` into `ml/models/run1/`, and rebuild. That folder is mounted
into the container read-only.

To stop: `docker compose --profile app down`. Add `-v` to also delete the database and the
uploaded images.

## Common problems

**`jwt_secret_key` field required, or "at least 32 characters"**
`.env` is missing or `JWT_SECRET_KEY` is too short. Check that the file is in the repository
root or in `backend/`.

**`Role 'user' is missing. Run alembic upgrade head first.`**
The database exists but the migration has not been applied.

**`connection refused` on port 5432**
PostgreSQL is not running. `docker compose ps` shows whether the container is up.

**Port 5432 or 8000 already in use**
Another PostgreSQL or backend is running. Stop it, or change the port on the left side of
`ports:` in `docker-compose.yml` and in `DATABASE_URL`.

**Registration says the email is not valid**
Email validation rejects reserved domains such as `.local` and `.test`. Use `example.com`
addresses for test accounts.

**Frontend shows "Cannot reach the server"**
The backend is not running on port 8000, or `VITE_BACKEND_URL` points somewhere else.

**Uploads fail with 413 in Docker but work locally**
nginx allows 12 MB. If you raise `MAX_UPLOAD_MB`, raise `client_max_body_size` in
`frontend/nginx.conf` too.
