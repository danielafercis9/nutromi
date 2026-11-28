"""Nutromi recommendation API (contract: docs/api_contract.md).

Run from the project folder:
    .venv/Scripts/python -m uvicorn nutromi.api:app --app-dir src --host 0.0.0.0 --port 8000
Interactive docs: http://localhost:8000/docs
"""

import html
import json
import os
import re
import time
import unicodedata
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Literal

import numpy as np
import pandas as pd
import pyarrow.parquet as pq
from fastapi import FastAPI, HTTPException, Query
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field, model_validator

from nutromi.recommender import PROCESSED, Recommender, Request, RequestError, release_memory

# On a hosted server set NUTROMI_INTERACTIONS_PATH to a writable place (free hosts wipe it on every redeploy;
# move interactions to Supabase for anything permanent)
INTERACTIONS_PATH = Path(os.environ.get(
    "NUTROMI_INTERACTIONS_PATH",
    Path(__file__).resolve().parents[2] / "data" / "interactions" / "interactions.jsonl"))
STATE: dict = {}


@asynccontextmanager
async def lifespan(app: FastAPI):
    rec = Recommender()
    STATE["rec"] = rec
    # one sorted Arrow table + row offsets per recipe (a dict of 82k small DataFrames used ~480 MB)
    ri = pq.read_table(PROCESSED / "recipe_ingredients.parquet", use_threads=False,
                       columns=["recipe_id", "position", "raw_name", "quantity_raw", "quantity", "ingredient_id"])
    ri = ri.sort_by([("recipe_id", "ascending"), ("position", "ascending")]).combine_chunks()
    STATE["ri"] = ri
    STATE["ri_ids"] = ri.column("recipe_id").to_numpy()
    release_memory()
    STATE["search"] = [(i, _fold(f"{i} {x.name_es} {x.name_en}")) for i, x in rec.matcher.ingredients.items()]
    yield
    STATE.clear()


app = FastAPI(title="Nutromi recommender", version="0.2", lifespan=lifespan)


@app.exception_handler(RequestError)
async def request_error(_, exc: RequestError):
    return JSONResponse(status_code=422, content={"detail": str(exc)})


def _fold(text: str) -> str:
    """Lowercase without accents, so 'limon' finds 'Limón'."""
    return "".join(c for c in unicodedata.normalize("NFKD", text.lower()) if not unicodedata.combining(c))


# ------------------------------------------------------------------ models
class RecommendationRequest(BaseModel):
    pantry: list[str] = Field(..., min_length=1)
    max_budget_usd: float | None = Field(None, ge=0)
    max_time_min: int | None = Field(None, gt=0)
    goal: Literal["high_protein", "low_calorie", "balanced"] | None = None
    restrictions: list[str] = []
    diet: Literal["vegetarian", "vegan"] | None = None
    meal_type: list[Literal["main", "breakfast", "snack", "dessert", "drink", "sauce", "bread"]] | None = None
    servings: int = Field(1, ge=1)
    limit: int = Field(5, ge=1, le=20)
    model: Literal["baseline", "ltr"] | None = None
    liked_recipe_ids: list[int] = Field([], max_length=100)


class Interaction(BaseModel):
    request_id: str | None = None
    recipe_id: int
    event: Literal["opened", "saved", "cooked", "dismissed"]
    rank_shown: int | None = Field(None, ge=1)
    rating: int | None = Field(None, ge=1, le=5)
    user_id: str | None = None

    @model_validator(mode="after")
    def rating_only_when_cooked(self):
        if self.rating is not None and self.event != "cooked":
            raise ValueError("rating is only allowed with event 'cooked'")
        return self


# ------------------------------------------------------------------ endpoints
@app.get("/health")
def health():
    rec = STATE["rec"]
    models = ["baseline"] + (["ltr"] if rec.ltr is not None else [])
    return {"status": "ok", "recipes": len(rec.df), "ingredients": len(rec.matcher.ingredients),
            "models": models, "default_model": rec.default_model, "ltr_version": rec.ltr_version}


@app.get("/ingredients")
def ingredients(q: str = "", limit: int = Query(20, ge=1, le=100)):
    rec = STATE["rec"]
    needle = _fold(q.strip())
    word_start = re.compile(r"(?:^|[\s/(_-])" + re.escape(needle))  # "pollo" must not hit "repollo"
    hits = [i for i, text in STATE["search"] if word_start.search(text)]
    # names that start with the query first, then alphabetical by Spanish name
    hits.sort(key=lambda i: (not _fold(rec.matcher[i].name_es).startswith(needle), rec.matcher[i].name_es))
    units = rec.prices.grams_per_unit
    return {"items": [{"id": i, "name_es": rec.matcher[i].name_es, "name_en": rec.matcher[i].name_en,
                       "group": rec.matcher[i].group, "default_unit": "unit" if i in units else "g"}
                      for i in hits[:limit]]}


@app.post("/recommendations")
def recommendations(body: RecommendationRequest):
    return STATE["rec"].recommend(Request(**body.model_dump()))


@app.get("/recipes/{recipe_id}")
def recipe(recipe_id: int, pantry: str | None = None):
    rec = STATE["rec"]
    k = rec.by_id.get(recipe_id)
    if k is None:
        raise HTTPException(404, f"recipe {recipe_id} not found")
    r = rec.df.iloc[k]
    have = set(pantry.split(",")) if pantry else None
    items = []
    lo, hi = np.searchsorted(STATE["ri_ids"], [recipe_id, recipe_id + 1])
    for row in STATE["ri"].slice(lo, hi - lo).to_pylist():
        ing = rec.matcher[row["ingredient_id"]]
        quantity = row["quantity"]
        item = {"id": row["ingredient_id"], "name_es": ing.name_es, "name_en": ing.name_en,
                "original_text": f"{row['quantity_raw']} {row['raw_name']}".strip(),
                "quantity": None if quantity is None or quantity != quantity else float(quantity)}
        if have is not None:
            item["in_pantry"] = row["ingredient_id"] in have or ing.assumed_available
        items.append(item)
    cps = rec.cost_per_serving[k]
    return {
        "recipe_id": recipe_id,
        "name": html.unescape(r["name"]),
        "meal_type": r["meal_type"],
        "category": r["category"],
        "total_time_min": int(r["total_min"]),
        "servings": None if pd.isna(r["servings"]) else int(r["servings"]),
        "ingredients": items,
        "instructions": [html.unescape(s) for s in rec.ids("instructions", k)],
        "nutrition_per_serving": {"kcal": round(float(r["kcal"])), "protein_g": round(float(r["protein_g"]), 1),
                                  "carbs_g": round(float(r["carbs_g"]), 1), "fat_g": round(float(r["fat_g"]), 1)},
        "nutrition_reliable": bool(r["nutrition_reliable"]),
        "cost_per_serving_usd": None if pd.isna(cps) else round(float(cps), 2),
        "allergens": rec.ids("allergens", k),
        "is_vegetarian": bool(r["is_vegetarian"]),
        "is_vegan": bool(r["is_vegan"]),
        "rating": None if pd.isna(r["rating"]) else float(r["rating"]),
        "review_count": int(r["review_count"]),
        "source": "Food.com (research dataset)",
    }


@app.post("/interactions", status_code=201)
def interactions(body: Interaction):
    if body.recipe_id not in STATE["rec"].by_id:
        raise HTTPException(404, f"recipe {body.recipe_id} not found")
    INTERACTIONS_PATH.parent.mkdir(parents=True, exist_ok=True)
    record = {"ts": time.strftime("%Y-%m-%dT%H:%M:%S"), **body.model_dump()}
    with open(INTERACTIONS_PATH, "a", encoding="utf-8") as f:
        f.write(json.dumps(record, ensure_ascii=False) + "\n")
    return {"status": "saved"}
