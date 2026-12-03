# Nutromi: recommendation model

**Live API:** https://nutromi-api.onrender.com (try it at [/docs](https://nutromi-api.onrender.com/docs)).
It sleeps after 15 minutes without use, so the first request can take ~1 minute.

Recommends recipes from what a student has in the pantry, their budget, time and nutrition goal.

## Setup (Windows)

```powershell
python -m venv .venv
.venv\Scripts\python -m pip install -r requirements.txt
```

Put the Kaggle Food.com "Recipes and Reviews" (irkaal) files in `data/raw/` (`recipes.csv`, later `reviews.csv`).

## Pipeline

| Step | Script | Output |
|---|---|---|
| 1. Audit the dataset | `scripts/01_audit_recipes.py` | `reports/audit_report.md`, `data/processed/recipes_parsed.parquet` |
| 2. Build catalog + ingredient dictionary + meal type | `scripts/02_build_catalog.py` | `data/processed/catalog.parquet`, `data/processed/recipe_ingredients.parquet`, `reports/catalog_report.md` |

All recipe types stay in the catalog (meals, desserts, drinks, sauces, breads); each gets a `meal_type`
the app can filter on. Step 1 only removes broken data; time, budget and nutrition limits are applied per
request. A recipe is kept only if every ingredient is recognized (safety for allergen/diet filters).
| 3. Ecuador price table | `scripts/03_price_report.py` (logic: `src/nutromi/costs.py`, decisions: `docs/pricing.md`) | `data/reference/price_observations.csv`, `data/reference/portions.csv`, `reports/price_report.md` |
| 4. Baseline recommender + API | `src/nutromi/recommender.py`, `src/nutromi/api.py` | run the API (below) |
| 5a. Learning-to-rank data from reviews | `scripts/04_build_ltr_dataset.py` (needs `data/raw/reviews.parquet` from the Kaggle zip) | `data/processed/ltr_*.parquet`, `data/processed/recipe_popularity.parquet` |
| 5b. Train XGBoost ranker + evaluate vs baseline | `scripts/05_train_evaluate.py` (features: `src/nutromi/features.py`) | `models/ltr_v1.json`, `reports/evaluation_report.md` |

The same training and evaluation, explained step by step with charts (in Spanish):
`notebooks/entrenamiento_ranker.ipynb`.

## Run the API

```powershell
.venv\Scripts\python -m uvicorn nutromi.api:app --app-dir src --host 0.0.0.0 --port 8000
```

Then open `http://localhost:8000/docs` to try every call. The JSON shapes are in `docs/api_contract.md`.
To put it online for the app (free on Render, via GitHub), follow `docs/deployment.md`.

Two models answer the same call (request field `model`):
- `baseline` (step 4): rule-based on purpose, hard filters + a weighted score (pantry coverage 45%,
  nutrition goal 25%, cost 15%, rating 15%). The comparison point.
- `ltr` (step 5, default): XGBoost learning-to-rank model trained on Food.com reviews, using pantry fit,
  taste similarity to `liked_recipe_ids` (TF-IDF), popularity and recipe features, mixed 50/50 with the
  rule score so recommendations stay cookable. Results: `reports/evaluation_report.md`.

## Folders

- `src/nutromi/`: reusable code (parsing, ingredient matching, later the recommender)
- `data/reference/ingredients.csv`: hand-made ingredient dictionary (committed). Rules are tried **top to bottom** and the first match wins, so put specific names above general ones. Run `.venv\Scripts\python -m pytest tests -q` after every edit.
- `tests/`: matcher tests (`.venv\Scripts\python -m pytest tests -q`)
- `scripts/`: numbered pipeline steps, run in order
- `notebooks/`: step-by-step explanation of the model training and evaluation (with charts)
- `data/raw/`: original downloads (not committed)
- `data/processed/`: generated files (not committed)
- `reports/`: audit and experiment results
- `docs/api_contract.md`: JSON agreed with the app
