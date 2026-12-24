# Demo guide

A plan for the final demonstration, about ten minutes, that walks through every success
criterion in SRD section 29.

## The day before

- The trained model is in place (`AI_BACKEND=torch`), and the Model info tab shows its test
  results. If the model is not ready, say so at the start and point out the "Demo output" banner.
- The app starts from a clean database: `alembic upgrade head`, then `seed_demo`. Or in Docker:
  `docker compose --profile app up -d --build` and
  `docker compose exec backend python -m app.scripts.seed_demo`.
- Pick three or four fundus images from the test split, so the model has not seen them. Try to
  include one healthy eye and one clearly diseased eye. Also keep a PDF or text file handy for
  the validation step.
- Run the Postman collection once to make sure the server is healthy.
- Open `ml/results/run1/confusion_matrix.png` and `metrics.json` in another window.
- Rehearse once on the laptop you will present from, with the projector resolution.

## Walkthrough

| Step | Account | What to show | Criterion |
| --- | --- | --- | --- |
| 1 | user@demo.example.com | log in | 1 |
| 2 | user | New analysis: drop the PDF first and show the error, then a real image and its preview | 2, 3 |
| 3 | user | result page: grade, confidence, the five probability bars | 4, 5 |
| 4 | user | switch between overlay and heatmap and explain the colours | 6 |
| 5 | user | back to the dashboard: the analysis is in the history; open an older one | 7 |
| 6 | radiologist@demo.example.com | review queue, rate image quality, agree or correct the grade, add a note, submit | 8 |
| 7 | user | open the same result again: the radiologist's assessment is now shown | 8 |
| 8 | admin@demo.example.com | stats, user list, deactivate and reactivate an account, all analyses | 9 |
| 9 | admin | Model info tab with the test-set numbers | 11 |
| 10 | | the confusion matrix and per-class results from `ml/results/` | 11 |

## Questions to be ready for

- Why EfficientNet-B0? Small enough to train on a free GPU, strong ImageNet weights, suggested
  in the SRD.
- Why kappa? The grades are ordered; confusing Mild with Moderate is less wrong than confusing
  No DR with Proliferative, and kappa accounts for that.
- What does Grad-CAM show? Where the model's evidence came from, at a coarse 7x7 resolution.
  It is not a lesion map.
- How did you avoid data leakage? A fixed split saved to CSV, grouped by patient when the
  dataset has patient ids. Say which dataset you used and whether it had them.
- Is it a diagnosis? No. It is decision support, and a radiologist reviews each result.
