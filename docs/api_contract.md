# Nutromi recommender: API contract (v0.4, implemented)

- v0.4: two models behind the same call. Optional request fields `model` (`"ltr"` = learned ranker, the
  default once trained; `"baseline"` = rule-based) and `liked_recipe_ids` (personalizes `ltr`).
  `/health` lists the available models. Everything else is unchanged.

- v0.3 (now running, `src/nutromi/api.py`): `why` is an object with `es` and `en` (the app shows the one that
  matches its language); missing ingredients include `name_en` and `price_source`; `/ingredients` items
  include `group`; new `GET /health`; `/recipes/{id}` adds allergens, diet flags and cost per serving;
  `POST /interactions` returns `201`.
- v0.2: added `meal_type` and `nutrition_reliable`; `servings` and `cost_per_serving_usd` can be `null`.

This is the agreement between the Android app (Kotlin) and the recommendation backend (Python/FastAPI).

- **Live base URL: `https://nutromi-api.onrender.com`** (works from any network). Try every call in the
  browser at https://nutromi-api.onrender.com/docs
- The free server sleeps after 15 min without requests; the first request then takes ~1 minute. Use a
  60–90 s timeout and show a "waking up the server…" message; later requests take ~0.5 s.
- Local alternative: `.venv\Scripts\python -m uvicorn nutromi.api:app --app-dir src --host 0.0.0.0 --port 8000`
  (from the project folder), then `http://<laptop-ip>:8000` from a phone on the same Wi-Fi, or
  `http://10.0.2.2:8000` from the Android emulator.
- Format: JSON, UTF-8. Money in USD, energy in kcal, macros in grams, time in minutes.
- Auth: `Authorization: Bearer <Supabase JWT>` is planned; the current version accepts requests without it.

---

## 0. `GET /health`

`{ "status": "ok", "recipes": 81951, "ingredients": 247, "models": ["baseline", "ltr"], "default_model": "ltr", "ltr_version": "ltr_v1" }`

## 1. `GET /ingredients?q=<text>&limit=20`

Autocomplete for the "My Fridge" screen. **The app sends ingredient `id`s, never free text.** Search ignores
accents and matches the start of words in the id, Spanish or English name (`limon` finds Limón; `pollo` doesn't
return *repollo*). An empty `q` lists everything.

```json
{
  "items": [
    { "id": "chicken_breast", "name_es": "Pechuga de pollo", "name_en": "Chicken breast", "group": "meat", "default_unit": "g" },
    { "id": "egg", "name_es": "Huevos", "name_en": "Eggs", "group": "egg", "default_unit": "unit" }
  ]
}
```

## 2. `POST /recommendations`

The main call behind "What can I cook?"

### Request

```json
{
  "pantry": ["rice", "egg", "onion", "tomato", "tuna"],
  "max_budget_usd": 3.0,
  "max_time_min": 30,
  "goal": "high_protein",
  "restrictions": ["peanut"],
  "diet": null,
  "meal_type": null,
  "servings": 1,
  "limit": 5,
  "model": null,
  "liked_recipe_ids": [188690, 54122]
}
```

| Field | Type | Required | Notes |
|---|---|---|---|
| `pantry` | string[] | yes (≥ 1) | ingredient ids from `/ingredients` |
| `max_budget_usd` | number \| null | no | maximum **extra** money to spend on missing ingredients (hard filter) |
| `max_time_min` | int \| null | no | hard limit; recipes above it are never returned |
| `goal` | enum \| null | no | `high_protein`, `low_calorie`, `balanced` |
| `restrictions` | string[] | no | allergens (`milk`, `egg`, `peanut`, `tree_nut`, `wheat`, `soy`, `fish`, `shellfish`, `sesame`) and/or ingredient ids to exclude (hard filter) |
| `diet` | enum \| null | no | `vegetarian`, `vegan` (hard filter) |
| `meal_type` | enum[] \| null | no | `main`, `breakfast`, `snack`, `dessert`, `drink`, `sauce`, `bread`. **`null` = every type except `sauce`.** Example: `["dessert", "drink"]` |
| `servings` | int | no | default 1 |
| `limit` | int | no | default 5, max 20 |
| `model` | enum \| null | no | `ltr` (learned ranker) or `baseline` (rule-based). `null` = default (`ltr` once trained). The response's `model_version` says which one answered |
| `liked_recipe_ids` | int[] | no | recipes this user saved, cooked or rated ≥ 4 (most recent first, max 100). The `ltr` model uses them to match the user's taste; `baseline` ignores them |

Rules the backend always applies (both models): a recipe must use **at least one of the pantry's main
ingredients** (salt, pepper, water, herbs and spices don't count) and have **at least 2 main ingredients**.
Hard filters are identical for both models; they only differ in the order of the recipes that pass.
`ltr` = 50% learned ranker + 50% the baseline's pantry/cost/rating score (so results stay cookable);
a `goal` is then mixed in at 25% for both models. `score` is comparable only within one response.

### Response

```json
{
  "model_version": "baseline_v0",
  "request_id": "3f2c9a1b",
  "results": [
    {
      "recipe_id": 188690,
      "name": "Greek-Style Pasta Skillet",
      "meal_type": "main",
      "rank": 1,
      "score": 0.82,
      "total_time_min": 30,
      "coverage": 0.75,
      "have_ingredients": ["onion", "tomato", "pasta"],
      "missing_ingredients": [
        { "id": "ground_beef", "name_es": "Carne molida", "name_en": "Ground beef",
          "estimated_cost_usd": 4.13, "price_source": "observed" }
      ],
      "missing_cost_usd": 4.13,
      "cost_per_serving_usd": 1.62,
      "price_coverage": 0.9,
      "nutrition_per_serving": { "kcal": 327, "protein_g": 22.1, "carbs_g": 30.4, "fat_g": 12.8 },
      "nutrition_reliable": true,
      "why": {
        "es": "Tienes 3 de 4 ingredientes · te falta carne molida (~$4.13) · 30 min · 22 g de proteína",
        "en": "You have 3 of 4 ingredients · you only need ground beef (~$4.13) · 30 min · 22 g protein"
      }
    }
  ]
}
```

- `coverage` = share of the recipe's **main** ingredients already in the pantry (0–1). Salt, pepper, water,
  herbs and spices are assumed at home and never listed as missing.
- `missing_cost_usd` = price of the smallest package of each missing ingredient. **Always an estimate**;
  show it as "~$4.13". `price_source` per item: `observed` (real supermarket price) or `group_estimate` /
  `global_estimate` (guessed from similar ingredients).
- `price_coverage` < 1 means some ingredients have no Ecuador price yet. Show "price partially estimated".
- `cost_per_serving_usd` can be `null`: about a third of recipes (many desserts and breads) don't say how many
  servings they make. Show `missing_cost_usd` instead. How costs are estimated: `docs/pricing.md`.
- `nutrition_reliable` is `false` for those same recipes: their nutrition numbers seem to be for the whole
  recipe. The `goal` doesn't score them, and the app should not add them to the daily log automatically.
  Suggested label: "nutrición por porción no disponible" / "nutrition per serving not available".
- `why`: show `why.es` or `why.en` depending on the app's language (or the device's).
- `meal_type`: Food.com has no "side dish" category, so savory sides and mains are both `main`.
- `results` can be empty (no recipe passes the filters). Show a friendly message, not an error.
- Recipe names and instructions are in English (Food.com).

## 3. `GET /recipes/{recipe_id}?pantry=rice,egg`

The recipe detail screen.

```json
{
  "recipe_id": 188690,
  "name": "Greek-Style Pasta Skillet",
  "meal_type": "main",
  "category": "One Dish Meal",
  "total_time_min": 30,
  "servings": 4,
  "ingredients": [
    { "id": "ground_beef", "name_es": "Carne molida", "name_en": "Ground beef",
      "original_text": "12 lean ground beef", "quantity": 12, "in_pantry": false }
  ],
  "instructions": ["Brown the beef with the onion...", "..."],
  "nutrition_per_serving": { "kcal": 327, "protein_g": 22.1, "carbs_g": 30.4, "fat_g": 12.8 },
  "nutrition_reliable": true,
  "cost_per_serving_usd": 1.62,
  "allergens": ["wheat"],
  "is_vegetarian": false,
  "is_vegan": false,
  "rating": 4.5,
  "review_count": 12,
  "source": "Food.com (research dataset)"
}
```

`in_pantry` only appears if the app sends `?pantry=...` (salt/pepper/water count as in the pantry).
`servings` can be `null`. Food.com quantities have no units, so `original_text` is what to show.

## 4. `POST /interactions` → `201 { "status": "saved" }`

Feedback the model learns from (the "likes" and "I cooked it" in the pipeline diagram). Send one per event.

```json
{
  "request_id": "3f2c9a1b",
  "recipe_id": 188690,
  "event": "cooked",
  "rank_shown": 1,
  "rating": 5,
  "user_id": "optional-app-user-id"
}
```

`event` ∈ `opened`, `saved`, `cooked`, `dismissed`. `rating` (1–5) only with `cooked`.
When a recipe is `cooked`, the app also adds `nutrition_per_serving × servings` to the daily log
(only if `nutrition_reliable`). The backend currently appends events to `data/interactions/interactions.jsonl`.

## Errors

`422` invalid request (unknown ingredient id, bad enum, `limit` > 20, empty pantry…) · `404` unknown recipe ·
`500` server error. The body has a `detail` field (a message, or FastAPI's list of field errors).

## Open questions for the team

1. Is the daily log stored by the app in Supabase directly, or through this API?
2. Should interactions go to Supabase instead of the local file?
