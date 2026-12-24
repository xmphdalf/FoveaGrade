# Architecture

We kept the design to what the SRD asks for: one React frontend, one FastAPI backend, one
PostgreSQL database and a folder for image files. The AI code runs inside the backend process.
There are no separate services.

```
Browser --> React app (Vite dev server, or nginx in Docker)
                |  JSON over HTTP, JWT in the Authorization header
                v
            FastAPI backend
                +-- auth and role checks        app/api/deps.py
                +-- routes                      app/api/routes/
                +-- AI pipeline (in process)    app/ai/
                +-- PostgreSQL                  app/models/, alembic/
                +-- file storage                backend/storage/ (not web-accessible)
```

## Backend layout

| Folder | Contents |
| --- | --- |
| `app/core/` | settings from environment variables, password hashing, JWT, the error messages from SRD section 20 |
| `app/db/` | SQLAlchemy engine and session |
| `app/models/` | the tables (see database.md) |
| `app/schemas/` | Pydantic request and response models |
| `app/api/routes/` | `auth`, `profile`, `predictions`, `admin`, `radiologist` |
| `app/api/deps.py` | `get_current_user` and `require_roles(...)` |
| `app/services/` | file storage, user creation, turning database rows into API responses |
| `app/ai/` | preprocessing, model loading, Grad-CAM |
| `app/scripts/` | `create_user` and `seed_demo` command-line tools |

Routes stay thin: they check input, call a service or the AI pipeline, and save. Anything
used by more than one route lives in `services/`.

## Frontend layout

| Folder | Contents |
| --- | --- |
| `src/lib/` | `api.ts` (fetch wrapper that adds the token and turns errors into messages), shared types, `useApi` hook |
| `src/auth/` | login state (`AuthContext`) and route guards (`ProtectedRoute`, `GuestOnly`) |
| `src/components/` | layout, result view, probability bars, tables, protected image loader |
| `src/pages/` | one folder per role: `user/`, `admin/`, `radiologist/`, plus login, register, profile |

Each role has its own home page. If someone types a URL for another role, the route guard
sends them back to their own dashboard; the backend refuses the request anyway.

## What happens when a user uploads an image

1. The browser sends the file to `POST /api/predictions` with the user's token.
2. The backend checks the declared type, then the file size, then opens the file with Pillow
   to make sure it really is a JPEG or PNG, is not corrupt, and is at least 224 px on the
   short side. Nothing reaches the model until these checks pass.
3. The file is saved under a random name (`u<user id>_<uuid>.jpg`), so two users can never
   overwrite each other's images.
4. The image is resized to 224x224 and normalised the same way as in training.
5. The model returns five probabilities. The highest one is the predicted grade.
6. Grad-CAM is computed for that grade and saved as two PNGs, a heatmap and an overlay.
7. The image record, prediction, five probability rows and the Grad-CAM record are committed
   in one transaction. If any step fails, the transaction is rolled back, the saved files are
   deleted, and the user sees "The image could not be analyzed at this time."

The model is loaded once when the backend starts, not on every request.

## Security

These are the measures behind SRD section 14.3 and section 18.

**Passwords** are hashed with bcrypt and never returned by the API. Validation errors do not
echo submitted values back, so a password typed into the wrong field is not reflected.

**Login** returns a JWT signed with `JWT_SECRET_KEY` (HS256). It carries the user id, role, an
expiry (60 minutes by default) and a unique id. The frontend keeps it in `localStorage` and
sends it as a Bearer token.

**Logout** adds the token's unique id to the `revoked_tokens` table, so the token stops working
immediately rather than at expiry. Expired entries are cleared on later logouts.

**Every request** reloads the user from the database. Deactivating an account takes effect on
the user's next request, not when their token runs out.

**Roles** are enforced in the backend with `require_roles`. Only users can upload. Admin routes
need the admin role, radiologist routes the radiologist role.

**Records** are visible to their owner, to admins and to radiologists. Anyone else gets a 404
rather than a 403, so ids cannot be probed.

**Files** live in `backend/storage/`, which no web server exposes. Images and heatmaps are only
served through API routes that apply the same visibility rule. The frontend fetches them with
the token and shows them from memory.

**Configuration** such as the database password and JWT secret comes from environment variables.
The JWT secret has no default; the backend refuses to start without one.

Known limitations, acceptable for a prototype but worth stating in the report: there is no
login rate limiting, no password reset by email, and a token in `localStorage` could be read by
injected script if the frontend ever had an XSS bug.
