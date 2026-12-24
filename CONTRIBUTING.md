# Contributing

A few rules that keep the repository easy to work in.

## Branches and pull requests

- `main` should always run. Nobody pushes to it directly.
- Make a branch per piece of work: `feature/admin-search`, `fix/upload-size-error`,
  `ml/class-weights-experiment`, `docs/setup-windows`.
- Open a pull request into `main` when it works. At least one other person reviews it.
  The CI checks (lint, tests, frontend build) must pass before merging.
- Keep pull requests small. One feature or fix each is easier to review and to undo.

## Commits

Write the message as what the commit does, in the present tense:

```
Add search box to admin user list
Fix 500 error when uploaded PNG has no size
```

## Before you push

```bash
# Python (from the repository root)
ruff check backend ml
ruff format backend ml
cd backend && pytest

# Frontend
cd frontend
npm run format
npm run build
```

## Things that must not be committed

- `.env` or any password, key or token
- datasets, images from patients, or anything in `backend/storage/`
- model weights (`*.pt`); share them through Kaggle or Drive and record where they are
- `node_modules/`, `.venv/`, `dist/`

`.gitignore` already covers these, but check `git status` before committing.

## Changing the database

Edit `backend/app/models/entities.py`, then generate a migration and commit both together. The
steps are in [docs/database.md](docs/database.md).

## Keeping training and the app in step

If you change the class list, the input size, or the preprocessing, change it in both
`ml/retinasense_ml/` and `backend/app/ai/`, and retrain. The backend test
`test_training_and_serving_preprocessing_match` will fail if the preprocessing drifts apart.

## Reporting results

Only quote numbers that came from `ml/evaluate.py` on the test split, and keep the `results/`
folder that produced them.
