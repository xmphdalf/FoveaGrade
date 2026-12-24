# Database

PostgreSQL holds the structured data; image files stay on disk and the database stores only
their names. The schema is created by the single migration
`backend/alembic/versions/0001_initial_schema.py`, which also inserts the three roles.

```mermaid
erDiagram
    roles ||--o{ users : has
    users ||--o{ fundus_images : uploads
    users ||--o{ predictions : owns
    fundus_images ||--o{ predictions : "analysed in"
    model_versions ||--o{ predictions : produced
    predictions ||--|{ class_probabilities : "five per prediction"
    predictions ||--o{ explanations : "Grad-CAM"
    predictions ||--o{ radiologist_reviews : reviewed
    users ||--o{ radiologist_reviews : writes
```

## Tables

**roles**: `admin`, `user`, `radiologist`. Inserted by the migration with ids 1, 2 and 3.

**users**: email (unique, stored in lower case), full name, phone, bcrypt password hash,
role, `is_active`, created and updated times, last login time.

**fundus_images**: one row per upload. Owner, the original file name as uploaded, the random
stored name, content type, size in bytes, width and height.

**model_versions**: the model that produced a prediction. Name, version, architecture,
`is_stub` (true for the placeholder), and `evaluation_metrics`, a JSON copy of the test-set
results from `model_card.json`. A row is added the first time a model version is used.

**predictions**: one per analysis. Image, owner, model version, status, predicted class (0-4)
and its label, confidence, and how long preprocessing plus inference took.

**class_probabilities**: exactly five rows per prediction, one per class, with a check that
each probability is between 0 and 1.

**explanations**: the Grad-CAM record. Method, target class, the layer used, and the stored
names of the heatmap and overlay PNGs.

**radiologist_reviews**: image quality (`acceptable`, `poor`, `ungradable`), whether the
radiologist agrees with the AI, their final class and label, notes, reviewer and time. A
radiologist can review a given prediction only once.

**revoked_tokens**: tokens ended by logout, kept until they would have expired anyway. This is
the only table not listed in SRD section 11; without it, logout could not invalidate a JWT.

Deleting a user deletes their images, predictions and everything attached to them
(`ON DELETE CASCADE`). The app itself never deletes users; admins deactivate them instead.

## Changing the schema

1. Edit `backend/app/models/entities.py`.
2. Generate a migration: `alembic revision --autogenerate -m "short description"`.
3. Read the generated file. Autogenerate misses some things (renamed columns, data changes).
4. Apply it: `alembic upgrade head`. Check you can go back with `alembic downgrade -1`.
5. Commit the model change and the migration together.

Never edit a migration that has already been merged; add a new one instead.
