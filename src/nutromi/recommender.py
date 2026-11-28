"""Recommender: hard filters + one of two rankers (request field `model`).

- "baseline" (step 4): the hand-weighted rule score below. Comparison point for the learned model.
- "ltr" (step 5): XGBoost learning-to-rank model (models/ltr_v1.json, features in features.py)
  re-orders the baseline's best 3,000 candidates. Served score = 50% ranker + 50% rule score,
  because the ranker alone ignores pantry fit (see reports/evaluation_report.md). Both models use
  exactly the same hard filters.

Hard filters (a recipe that fails one is never returned):
- meal_type: the requested types; when none is requested, every type except "sauce"
- max_time_min, diet (vegetarian / vegan), restrictions (allergens or ingredient ids)
- pantry: the recipe must use at least one pantry item among its main ("core") ingredients,
  i.e. not counting salt / pepper / water / herbs / spices, and have at least 2 main ingredients
- max_budget_usd: estimated cost of the missing ingredients (smallest packages)

Score (0-1) = weighted mix of
- coverage: share of the recipe's core ingredients already in the pantry (60%) mixed with the
  share of the pantry's main items the recipe uses (40%)
- goal: high_protein / low_calorie / balanced, from nutrition per serving. Not used when there
  is no goal or the recipe's nutrition is unreliable (no servings count); its weight is then
  spread over the other parts
- cost: cheaper missing ingredients score higher
- rating: Food.com rating, shrunk towards the average when there are few reviews
"""

import ctypes
import gc
import html
import json
import sys
import uuid
from dataclasses import dataclass, field
from pathlib import Path

import numpy as np
import pandas as pd
import pyarrow as pa
import pyarrow.parquet as pq
from scipy import sparse

from nutromi.costs import PriceBook
from nutromi.ingredients import ALLERGENS, IngredientMatcher
from nutromi.meal_type import MEAL_TYPES

PROCESSED = Path(__file__).resolve().parents[2] / "data" / "processed"
POPULARITY_PATH = PROCESSED / "recipe_popularity.parquet"
LTR_PATH = Path(__file__).resolve().parents[2] / "models" / "ltr_v1.json"
MODEL_VERSION = "baseline_v0"
MODELS = ("baseline", "ltr")
LIST_COLUMNS = ["ingredient_ids", "core_ingredient_ids", "allergens", "instructions"]
UNUSED_COLUMNS = {"keywords", "prep_min", "cook_min", "fiber_g", "sugar_g", "sodium_mg", "n_unique_ingredients"}
LTR_CANDIDATES = 3000  # the learned ranker re-orders the baseline's best 3,000 candidates
LTR_ML_SHARE = 0.5     # served score = 50% learned ranker + 50% rule (pantry fit, cost, rating)


pa.set_memory_pool(pa.system_memory_pool())  # Arrow's own allocator keeps ~150 MB reserved after loading


def release_memory():
    """Give memory freed after loading back to the operating system (free hosts allow only 512 MB)."""
    gc.collect()
    pa.default_memory_pool().release_unused()
    if sys.platform.startswith("linux"):
        try:
            ctypes.CDLL("libc.so.6").malloc_trim(0)
        except OSError:
            pass


def minmax(x):
    """Scale scores to 0..1 within one request (constant scores -> 0.5)."""
    spread = x.max() - x.min()
    return (x - x.min()) / spread if spread > 0 else np.full(len(x), 0.5)

BASELINE_WEIGHTS = {"coverage": 0.45, "goal": 0.25, "cost": 0.15, "rating": 0.15}
MIN_CORE_INGREDIENTS = 2  # hides 1-ingredient "recipes" (steamed rice, boiled eggs, spice mixes)
PANTRY_USE_SHARE = 0.4    # coverage part = 60% "share of the recipe you have" + 40% "share of your pantry used"
GOALS = ("high_protein", "low_calorie", "balanced")
DIETS = ("vegetarian", "vegan")
DEFAULT_MEAL_TYPES = tuple(t for t in MEAL_TYPES if t != "sauce")

PROTEIN_TARGET_G = 30      # high_protein: 30 g per serving or more scores 1
KCAL_CEILING = 800         # low_calorie: 0 kcal scores 1, >= 800 kcal scores 0
BALANCED_SPLIT = (0.20, 0.50, 0.30)  # share of kcal from protein, carbs, fat
COST_REFERENCE_USD = 10.0  # cost score when no budget is given: $0 -> 1, >= $10 -> 0
RATING_PRIOR_REVIEWS = 5   # Bayesian shrinkage strength


class RequestError(ValueError):
    """Invalid request (unknown ids, bad enum value). The API turns it into HTTP 422."""


@dataclass
class Request:
    pantry: list[str]
    max_budget_usd: float | None = None
    max_time_min: int | None = None
    goal: str | None = None
    restrictions: list[str] = field(default_factory=list)
    diet: str | None = None
    meal_type: list[str] | None = None
    servings: int = 1
    limit: int = 5
    model: str | None = None  # "baseline" or "ltr"; None = the default (ltr once trained)
    liked_recipe_ids: list[int] = field(default_factory=list)  # used by "ltr" only


def goal_score(goal, kcal, protein, carbs, fat):
    """Vectorized goal score in [0, 1]."""
    if goal == "high_protein":
        return np.clip(protein / PROTEIN_TARGET_G, 0, 1)
    if goal == "low_calorie":
        return np.clip(1 - kcal / KCAL_CEILING, 0, 1)
    if goal == "balanced":
        energy = 4 * protein + 4 * carbs + 9 * fat
        with np.errstate(divide="ignore", invalid="ignore"):
            shares = np.stack([4 * protein, 4 * carbs, 9 * fat]) / energy
        distance = np.abs(shares - np.array(BALANCED_SPLIT)[:, None]).sum(axis=0) / 2  # 0..1
        return np.nan_to_num(1 - distance, nan=0.0)
    raise RequestError(f"unknown goal '{goal}'")


class Recommender:
    def __init__(self, catalog_path: Path = PROCESSED / "catalog.parquet",
                 matcher: IngredientMatcher | None = None, prices: PriceBook | None = None,
                 weights: dict | None = None, min_core: int = MIN_CORE_INGREDIENTS,
                 pantry_use_share: float = PANTRY_USE_SHARE, ltr_path: Path = LTR_PATH):
        self.matcher = matcher or IngredientMatcher()
        self.prices = prices or PriceBook(self.matcher)
        self.weights = weights or BASELINE_WEIGHTS
        self.min_core = min_core                  # recipes with fewer main ingredients are never shown
        self.pantry_use_share = pantry_use_share  # part of "coverage" that rewards using more of the pantry
        # List columns stay as compact Arrow arrays (millions of Python objects otherwise: ~400 MB);
        # read one row with self.ids(column, row). Unused columns are not loaded.
        table = pq.read_table(catalog_path, use_threads=False,  # one column at a time: lower peak memory
                              columns=[c for c in pq.read_schema(catalog_path).names if c not in UNUSED_COLUMNS])
        self._lists = {c: table.column(c).combine_chunks() for c in LIST_COLUMNS}
        df = table.drop_columns(LIST_COLUMNS).to_pandas()
        del table
        self.df = df
        self.package_usd = {i: self.prices.price(i).package_usd for i in self.matcher.ingredients}

        # recipe x ingredient matrices so a request is a few matrix-vector products
        self.ing_index = {i: k for k, i in enumerate(self.matcher.ingredients)}
        self.core_m = self._binary_matrix(self._lists["core_ingredient_ids"], self.ing_index)
        self.all_m = self._binary_matrix(self._lists["ingredient_ids"], self.ing_index)
        self.allergen_m = self._binary_matrix(self._lists["allergens"], {a: k for k, a in enumerate(ALLERGENS)})
        self.price_vec = np.array([self.package_usd[i] for i in self.ing_index])
        self.core_cost = self.core_m @ self.price_vec
        self.n_core = df["n_core_ingredients"].to_numpy()

        # pantry-independent costs, computed once (same rules as PriceBook.recipe_cost, as matrix products)
        ids = list(self.ing_index)
        prices = [self.prices.price(i) for i in ids]
        paid = sparse.diags([0.0 if self.prices.is_free(i) else 1.0 for i in ids])
        paid_m = self.all_m @ paid
        n_paid = np.asarray(paid_m.sum(axis=1)).ravel()
        observed = paid_m @ np.array([p.source == "observed" for p in prices], dtype=float)
        self.price_coverage = np.where(n_paid > 0, np.round(observed / np.maximum(n_paid, 1), 2), 1.0)
        per_g = np.array([np.nan if p.per_g_usd is None else p.per_g_usd for p in prices])
        portion = np.array([self.prices.portion_g(i) or 0.0 for i in ids])
        per_serving = np.round(paid_m @ np.nan_to_num(per_g * portion, nan=0.0), 2)
        unknown_price = (paid_m @ np.isnan(per_g).astype(float)) > 0
        no_servings = df["servings"].isna().to_numpy()
        self.cost_per_serving = np.where(no_servings | unknown_price, np.nan, per_serving)
        mean_rating = df["rating"].mean()
        n = df["review_count"].to_numpy()
        r = df["rating"].fillna(mean_rating).to_numpy()
        bayes = (n * r + RATING_PRIOR_REVIEWS * mean_rating) / (n + RATING_PRIOR_REVIEWS)
        self.rating_score = (bayes - 1) / 4
        self.by_id = {rid: k for k, rid in enumerate(df["recipe_id"])}
        self._load_ltr(ltr_path)
        release_memory()

    def _load_ltr(self, path: Path):
        """Load the learned ranker if it has been trained; otherwise only the baseline is offered."""
        self.ltr = self.features = None
        self.ltr_version = None
        meta_path = path.with_name(path.stem + "_meta.json")
        if not (path.exists() and meta_path.exists() and POPULARITY_PATH.exists()):
            self.default_model = "baseline"
            return
        import xgboost as xgb
        from nutromi.features import FeatureBuilder
        meta = json.loads(meta_path.read_text(encoding="utf-8"))
        self.ltr = xgb.Booster(model_file=str(path))  # plain Booster: no scikit-learn needed on the server
        self.ltr_trees = int(meta["best_iteration"]) + 1
        self.ltr_features = meta["features"]
        self.ltr_version = meta["model_version"]
        self.features = FeatureBuilder(self)
        self.default_model = "ltr"

    def predict_ltr(self, features: pd.DataFrame) -> np.ndarray:
        import xgboost as xgb
        data = xgb.DMatrix(features[self.ltr_features])
        return self.ltr.predict(data, iteration_range=(0, self.ltr_trees))

    def ids(self, column: str, row: int) -> list:
        """One recipe's list column (ingredient_ids, core_ingredient_ids, allergens, instructions)."""
        return self._lists[column][row].as_py()

    def list_column(self, column: str) -> list[list]:
        """A whole list column as Python lists (pipeline scripts only; uses a lot of memory)."""
        return self._lists[column].to_pylist()

    @staticmethod
    def _binary_matrix(lists: pa.ListArray, index: dict):
        offsets = lists.offsets.to_numpy()
        values = lists.flatten().to_numpy(zero_copy_only=False)
        cols = pd.Index(list(index)).get_indexer(values)
        if (cols < 0).any():
            raise ValueError(f"unknown ids in catalog: {set(values[cols < 0])}")
        rows = np.repeat(np.arange(len(lists)), np.diff(offsets))
        m = sparse.csr_matrix((np.ones(len(rows)), (rows, cols)), shape=(len(lists), len(index)))
        m.sum_duplicates()
        m.data[:] = 1.0  # an id listed twice still counts once
        return m

    def _vector(self, ids, index):
        v = np.zeros(len(index))
        v[[index[i] for i in ids]] = 1
        return v

    # ---------------------------------------------------------------- validation
    def _validate(self, req: Request):
        known = self.matcher.ingredients
        unknown = [i for i in req.pantry if i not in known]
        if unknown:
            raise RequestError(f"unknown pantry ingredient id(s): {unknown}")
        bad = [x for x in req.restrictions if x not in known and x not in ALLERGENS]
        if bad:
            raise RequestError(f"unknown restriction(s): {bad} (use an allergen {list(ALLERGENS)} or an ingredient id)")
        if req.goal is not None and req.goal not in GOALS:
            raise RequestError(f"goal must be one of {GOALS}")
        if req.diet is not None and req.diet not in DIETS:
            raise RequestError(f"diet must be one of {DIETS}")
        if req.meal_type is not None:
            bad = [t for t in req.meal_type if t not in MEAL_TYPES]
            if bad or not req.meal_type:
                raise RequestError(f"meal_type must be a non-empty list of {MEAL_TYPES}")
        if not 1 <= req.limit <= 20:
            raise RequestError("limit must be between 1 and 20")
        if req.servings < 1:
            raise RequestError("servings must be >= 1")
        if req.model is not None and req.model not in MODELS:
            raise RequestError(f"model must be one of {MODELS}")
        if req.model == "ltr" and self.ltr is None:
            raise RequestError("model 'ltr' is not available (train it with scripts/05_train_evaluate.py)")
        unknown = [r for r in req.liked_recipe_ids if r not in self.by_id]
        if unknown:
            raise RequestError(f"unknown liked_recipe_ids: {unknown}")

    # ---------------------------------------------------------------- main entry
    def recommend(self, req: Request) -> dict:
        self._validate(req)
        model = req.model or self.default_model
        df = self.df
        pantry = frozenset(req.pantry)

        mask = df["meal_type"].isin(req.meal_type or DEFAULT_MEAL_TYPES).to_numpy().copy()
        if req.max_time_min is not None:
            mask &= (df["total_min"] <= req.max_time_min).to_numpy()
        if req.diet == "vegetarian":
            mask &= df["is_vegetarian"].to_numpy()
        elif req.diet == "vegan":
            mask &= df["is_vegan"].to_numpy()
        allergen_bans = [x for x in req.restrictions if x in ALLERGENS]
        ingredient_bans = [x for x in req.restrictions if x not in ALLERGENS]
        if allergen_bans:
            a_idx = {a: k for k, a in enumerate(ALLERGENS)}
            mask &= (self.allergen_m @ self._vector(allergen_bans, a_idx)) == 0
        if ingredient_bans:
            mask &= (self.all_m @ self._vector(ingredient_bans, self.ing_index)) == 0

        pantry_vec = self._vector(pantry, self.ing_index)
        have_count = self.core_m @ pantry_vec
        missing_cost_all = self.core_cost - self.core_m @ (pantry_vec * self.price_vec)
        mask &= have_count >= 1  # must use at least one main pantry ingredient
        mask &= self.n_core >= self.min_core
        if req.max_budget_usd is not None:
            mask &= missing_cost_all <= req.max_budget_usd + 1e-9

        request_id = uuid.uuid4().hex[:8]
        idx = np.flatnonzero(mask)
        if not len(idx):
            version = self.ltr_version if model == "ltr" else MODEL_VERSION
            return {"model_version": version, "request_id": request_id, "results": []}

        coverage = have_count[idx] / self.n_core[idx]
        missing_cost = missing_cost_all[idx]
        cost_ref = req.max_budget_usd if req.max_budget_usd else COST_REFERENCE_USD
        cost_s = np.clip(1 - missing_cost / cost_ref, 0, 1)
        n_pantry_core = sum(1 for i in pantry if i in self.ing_index and not self.prices.is_free(i))
        pantry_use = have_count[idx] / max(n_pantry_core, 1)
        coverage_term = (1 - self.pantry_use_share) * coverage + self.pantry_use_share * pantry_use
        parts = {"coverage": coverage_term, "cost": cost_s, "rating": self.rating_score[idx]}
        use_goal = np.zeros(len(idx), dtype=bool)
        if req.goal:
            sub = df.iloc[idx]
            parts["goal"] = goal_score(req.goal, sub["kcal"].to_numpy(), sub["protein_g"].to_numpy(),
                                       sub["carbs_g"].to_numpy(), sub["fat_g"].to_numpy())
            use_goal = sub["nutrition_reliable"].to_numpy()

        w = self.weights
        total = sum(w[p] * parts[p] for p in ("coverage", "cost", "rating"))
        weight_sum = np.full(len(idx), w["coverage"] + w["cost"] + w["rating"])
        rule_no_goal = total / weight_sum
        if req.goal:
            total = total + np.where(use_goal, w["goal"] * parts["goal"], 0)
            weight_sum = weight_sum + np.where(use_goal, w["goal"], 0)
        score = total / weight_sum
        model_version = MODEL_VERSION

        if model == "ltr":
            # two stages: the cheap baseline keeps the best candidates, the learned ranker re-orders them
            keep = np.argsort(-score, kind="stable")[:LTR_CANDIDATES]
            idx, coverage, missing_cost = idx[keep], coverage[keep], missing_cost[keep]
            liked = [self.by_id[r] for r in req.liked_recipe_ids]
            ml = self.predict_ltr(self.features.build(idx, list(pantry), liked_idx=liked))
            # the ranker alone ignores the pantry (Food.com users didn't care about it), so it is mixed
            # 50/50 with the rule score (agreed trade-off, see reports/evaluation_report.md)
            score = LTR_ML_SHARE * minmax(ml) + (1 - LTR_ML_SHARE) * minmax(rule_no_goal[keep])
            if req.goal:  # reviews carry no goal, so it is mixed in afterwards with the baseline's weight
                g, use_goal = parts["goal"][keep], use_goal[keep]
                score = np.where(use_goal, (1 - w["goal"]) * score + w["goal"] * g, score)
            model_version = self.ltr_version

        order = np.lexsort((-self.rating_score[idx], -score))[: req.limit]
        results = []
        for rank, j in enumerate(order, start=1):
            k = int(idx[j])
            core = self.ids("core_ingredient_ids", k)
            results.append(self._result(k, rank, float(score[j]), float(coverage[j]),
                                        [i for i in core if i in pantry], [i for i in core if i not in pantry],
                                        float(missing_cost[j]), req))
        return {"model_version": model_version, "request_id": request_id, "results": results}

    # ---------------------------------------------------------------- output
    def _result(self, k, rank, score, coverage, have, missing, missing_cost, req):
        r = self.df.iloc[k]
        ing = self.matcher.ingredients
        missing_items = [{"id": i, "name_es": ing[i].name_es, "name_en": ing[i].name_en,
                          "estimated_cost_usd": round(self.package_usd[i], 2),
                          "price_source": self.prices.price(i).source} for i in missing]
        cps = self.cost_per_serving[k]
        nutrition = {"kcal": round(float(r["kcal"])), "protein_g": round(float(r["protein_g"]), 1),
                     "carbs_g": round(float(r["carbs_g"]), 1), "fat_g": round(float(r["fat_g"]), 1)}
        return {
            "recipe_id": int(r["recipe_id"]),
            "name": html.unescape(r["name"]),
            "meal_type": r["meal_type"],
            "rank": rank,
            "score": round(score, 3),
            "total_time_min": int(r["total_min"]),
            "coverage": round(coverage, 2),
            "have_ingredients": have,
            "missing_ingredients": missing_items,
            "missing_cost_usd": round(missing_cost, 2),
            "cost_per_serving_usd": None if np.isnan(cps) else round(float(cps), 2),
            "price_coverage": float(self.price_coverage[k]),
            "nutrition_per_serving": nutrition,
            "nutrition_reliable": bool(r["nutrition_reliable"]),
            "why": self._why(len(have), len(have) + len(missing), missing_items, missing_cost, r),
        }

    @staticmethod
    def _why(n_have, n_core, missing_items, missing_cost, r):
        minutes = int(r["total_min"])
        protein = round(float(r["protein_g"])) if r["nutrition_reliable"] else None
        if missing_items:
            names_es = ", ".join(m["name_es"].split(" / ")[0].lower() for m in missing_items[:3])
            names_en = ", ".join(m["name_en"].split(" / ")[0].lower() for m in missing_items[:3])
            more = len(missing_items) - 3
            if more > 0:
                names_es += f" y {more} más"
                names_en += f" and {more} more"
            es = [f"Tienes {n_have} de {n_core} ingredientes", f"te falta {names_es} (~${missing_cost:.2f})"]
            en = [f"You have {n_have} of {n_core} ingredients", f"you only need {names_en} (~${missing_cost:.2f})"]
        else:
            es, en = ["Tienes todos los ingredientes"], ["You have every ingredient"]
        es.append(f"{minutes} min")
        en.append(f"{minutes} min")
        if protein is not None:
            es.append(f"{protein} g de proteína")
            en.append(f"{protein} g protein")
        return {"es": " · ".join(es), "en": " · ".join(en)}
