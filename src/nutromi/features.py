"""Features for the learning-to-rank model (step 5).

One row per (request, candidate recipe). The SAME code builds features for training
(scripts/04_build_ltr_dataset.py) and for live requests (Recommender with model="ltr"),
so training and serving cannot drift apart.

Feature groups (used for the ablation study):
- pantry:     how well the recipe fits the pantry (coverage, pantry use, missing items/cost,
              TF-IDF similarity between pantry and recipe ingredients)
- taste:      similarity to recipes the user liked (TF-IDF profile); 0 when unknown
- popularity: Food.com reviews (count, smoothed rating)
- recipe:     time, size, nutrition, cost per serving, meal type, vegetarian
"""

from pathlib import Path

import numpy as np
import pandas as pd
from scipy import sparse

from nutromi.meal_type import MEAL_TYPES


def tfidf(counts: sparse.csr_matrix) -> sparse.csr_matrix:
    """Same as scikit-learn's TfidfTransformer() defaults (smooth idf, L2-normalized rows), without
    importing scikit-learn on the server (saves ~60 MB of memory)."""
    n_docs = counts.shape[0]
    doc_freq = np.bincount(counts.indices, minlength=counts.shape[1])
    idf = np.log((1 + n_docs) / (1 + doc_freq)) + 1
    weighted = (counts @ sparse.diags(idf)).tocsr()
    norms = np.sqrt(np.asarray(weighted.multiply(weighted).sum(axis=1)).ravel())
    return (sparse.diags(1 / np.where(norms > 0, norms, 1)) @ weighted).tocsr()

PROCESSED = Path(__file__).resolve().parents[2] / "data" / "processed"
POPULARITY_PATH = PROCESSED / "recipe_popularity.parquet"
RATING_PRIOR_REVIEWS = 5

FEATURE_GROUPS = {
    "pantry": ["coverage", "pantry_use", "n_have", "n_missing", "missing_cost", "pantry_tfidf_sim"],
    "taste": ["has_profile", "profile_sim_mean", "profile_sim_max", "profile_meal_type_share"],
    "popularity": ["log_reviews", "bayes_rating"],
    "recipe": ["log_total_min", "n_core", "kcal", "protein_g", "carbs_g", "fat_g", "nutrition_reliable",
               "cost_per_serving", "is_vegetarian"] + [f"type_{t}" for t in MEAL_TYPES],
}
FEATURES = [f for group in FEATURE_GROUPS.values() for f in group]


class FeatureBuilder:
    def __init__(self, rec, popularity: pd.DataFrame | None = None):
        """rec: a Recommender (gives the catalog and its recipe x ingredient matrices)."""
        self.rec = rec
        df = rec.df
        if popularity is None:
            popularity = pd.read_parquet(POPULARITY_PATH)
        pop = popularity.set_index("recipe_id").reindex(df["recipe_id"]).fillna(0)
        self.n_rated = pop["n_rated"].to_numpy(dtype=float)
        self.rating_sum = pop["rating_sum"].to_numpy(dtype=float)
        self.mean_rating = self.rating_sum.sum() / max(self.n_rated.sum(), 1)

        # TF-IDF over canonical ingredients (salt / pepper / water excluded)
        keep = np.array([not rec.matcher[i].assumed_available for i in rec.ing_index], dtype=float)
        counts = (rec.all_m @ sparse.diags(keep)).tocsr()
        self.tfidf = tfidf(counts)
        self.idf_keep = keep

        self.meal_type = df["meal_type"].to_numpy()
        static = pd.DataFrame({
            "log_total_min": np.log1p(df["total_min"].to_numpy()),
            "n_core": rec.n_core,
            "kcal": df["kcal"], "protein_g": df["protein_g"], "carbs_g": df["carbs_g"], "fat_g": df["fat_g"],
            "nutrition_reliable": df["nutrition_reliable"].astype(float),
            "cost_per_serving": rec.cost_per_serving,
            "is_vegetarian": df["is_vegetarian"].astype(float),
            **{f"type_{t}": (df["meal_type"] == t).astype(float) for t in MEAL_TYPES},
        })
        self.static = static
        self.static_cols = list(static.columns)

    def build(self, idx: np.ndarray, pantry: list[str], liked_idx=None, own_ratings=None) -> pd.DataFrame:
        """Features for candidate recipes `idx` (catalog row numbers).

        liked_idx:   catalog rows of recipes the user liked (None/empty = unknown user)
        own_ratings: per candidate, the user's own rating to leave out of popularity (0 = none);
                     used only when building training/evaluation data
        """
        rec = self.rec
        idx = np.asarray(idx)
        pantry_vec = rec._vector([p for p in pantry if p in rec.ing_index], rec.ing_index)
        core = rec.core_m[idx]
        have = core @ pantry_vec
        n_core = rec.n_core[idx].astype(float)
        n_pantry_core = sum(1 for p in pantry if p in rec.ing_index and not rec.prices.is_free(p))
        missing_cost = rec.core_cost[idx] - core @ (pantry_vec * rec.price_vec)

        tf = self.tfidf[idx]
        p = pantry_vec * self.idf_keep
        p_norm = np.linalg.norm(p)
        pantry_sim = (tf @ p) / p_norm if p_norm else np.zeros(len(idx))

        out = {
            "coverage": have / np.maximum(n_core, 1),
            "pantry_use": have / max(n_pantry_core, 1),
            "n_have": have,
            "n_missing": n_core - have,
            "missing_cost": missing_cost,
            "pantry_tfidf_sim": pantry_sim,
        }

        if liked_idx is not None and len(liked_idx):
            liked_idx = np.asarray(liked_idx)
            sims = (tf @ self.tfidf[liked_idx].T).toarray()  # candidates x liked
            profile = np.asarray(self.tfidf[liked_idx].mean(axis=0)).ravel()
            profile /= np.linalg.norm(profile) or 1
            out["has_profile"] = np.ones(len(idx))
            out["profile_sim_mean"] = tf @ profile
            out["profile_sim_max"] = sims.max(axis=1)
            types = pd.Series(self.meal_type[liked_idx]).value_counts(normalize=True)
            out["profile_meal_type_share"] = pd.Series(self.meal_type[idx]).map(types).fillna(0).to_numpy()
        else:
            for f in FEATURE_GROUPS["taste"]:
                out[f] = np.zeros(len(idx))

        n = self.n_rated[idx].copy()
        s = self.rating_sum[idx].copy()
        if own_ratings is not None:
            own = np.asarray(own_ratings, dtype=float)
            n -= own > 0
            s -= own
        out["log_reviews"] = np.log1p(n)
        out["bayes_rating"] = (s + RATING_PRIOR_REVIEWS * self.mean_rating) / (n + RATING_PRIOR_REVIEWS)

        static = self.static.iloc[idx].reset_index(drop=True)
        features = pd.concat([pd.DataFrame(out), static], axis=1)
        return features[FEATURES]


def drop_taste(features: pd.DataFrame) -> pd.DataFrame:
    """The same rows as seen for an unknown user (no liked recipes)."""
    out = features.copy()
    out[FEATURE_GROUPS["taste"]] = 0.0
    return out
