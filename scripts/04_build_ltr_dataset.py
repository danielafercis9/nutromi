"""Step 5a - Build learning-to-rank data from Food.com reviews.

Reviews don't say what was in the user's pantry, so each "request" is simulated from the
user's own history (agreed design):
- events  = catalog recipes the user reviewed with 4-5 stars, in date order
- target  = one event; history = the user's events BEFORE it (at least 3)
- pantry  = the K main ingredients the user used most in the history recipes (K random 4..10)
- liked   = the history recipes (last 20)
- candidates = target + recipes the user never reviewed that pass the API's own rules
  (>= 1 pantry main ingredient, >= 2 main ingredients, not a sauce). Label 1 = target, 0 = others.
  Negatives are random and/or popularity-matched (similar review count as the target), because
  random negatives alone let "pick the most reviewed" win.
- popularity features of the target leave the user's own review out (no answer leak)

Global time split at CUTOFF (2010-01-01), so no information from after the test date is used:
- train / validation: events before the cutoff (validation = each user's last one, train = up to 8
  earlier ones with >= 3 events of history)
- test: each user's FIRST liked recipe after the cutoff; history = everything before the cutoff
- popularity features (training AND test lists) count only reviews written before the cutoff.
  The live API uses all reviews (data/processed/recipe_popularity.parquet).

Run:  .venv/Scripts/python scripts/04_build_ltr_dataset.py
Out:  data/processed/recipe_popularity.parquet, data/processed/ltr_{train,valid,test_random,test_matched}.parquet
"""

import sys
import time
from collections import Counter
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from nutromi.features import POPULARITY_PATH, FeatureBuilder  # noqa: E402
from nutromi.recommender import Recommender  # noqa: E402

PROCESSED = ROOT / "data" / "processed"
SEED = 42
CUTOFF = pd.Timestamp("2010-01-01", tz="UTC")
MIN_HISTORY = 3
MAX_TRAIN_TARGETS_PER_USER = 8
MAX_LIKED = 20
PANTRY_SIZE = (4, 10)
# negatives per list: (random, popularity-matched). Random negatives alone are too easy (the recipe a user
# chose has ~18 reviews, a random one ~1), so training mixes both and the test is reported both ways.
NEGATIVES = {"train": [(15, 14)], "valid": [(50, 49)], "test_random": [(99, 0)], "test_matched": [(0, 99)]}
SPLIT_OF = {"train": ["train"], "valid": ["valid"], "test": ["test_random", "test_matched"]}
POP_BINS = [0, 1, 2, 3, 5, 10, 20, 50, 100, 250, np.inf]  # review-count buckets for matching


def main():
    t0 = time.time()
    rng = np.random.default_rng(SEED)
    rec = Recommender()
    df = rec.df
    row_of = rec.by_id

    reviews = pd.read_parquet(ROOT / "data" / "raw" / "reviews.parquet",
                              columns=["RecipeId", "AuthorId", "Rating", "DateSubmitted"])
    reviews = reviews[reviews["RecipeId"].isin(row_of)]

    # popularity (ratings of 0 = comment without stars): all reviews for serving, pre-cutoff for the dataset
    def popularity_of(r):
        r = r[r["Rating"] > 0]
        pop = r.groupby("RecipeId")["Rating"].agg(n_rated="size", rating_sum="sum").reset_index()
        return pop.rename(columns={"RecipeId": "recipe_id"})

    popularity_of(reviews).to_parquet(POPULARITY_PATH, index=False)
    fb = FeatureBuilder(rec, popularity_of(reviews[reviews["DateSubmitted"] < CUTOFF]))

    reviewed_by = reviews.groupby("AuthorId")["RecipeId"].agg(lambda s: {row_of[r] for r in s})
    events = reviews[reviews["Rating"] >= 4].sort_values(["AuthorId", "DateSubmitted"])
    events = events.drop_duplicates(["AuthorId", "RecipeId"], keep="first")
    print(f"{len(events):,} liked reviews; {(events['DateSubmitted'] < CUTOFF).sum():,} before {CUTOFF.date()}")

    eligible_static = (rec.n_core >= 2) & (df["meal_type"].to_numpy() != "sauce")
    core_lists = rec.list_column("core_ingredient_ids")
    pop_bin = np.digitize(fb.n_rated, POP_BINS[1:-1], right=False)

    def sample(pool, target_bin, n_random, n_matched):
        picked = rng.choice(pool, size=min(n_random, len(pool)), replace=False) if n_random else np.array([], int)
        if n_matched:
            rest = pool[~np.isin(pool, picked)]
            for width in range(len(POP_BINS)):  # widen the bucket until there are enough recipes
                near = rest[np.abs(pop_bin[rest] - target_bin) <= width]
                if len(near) >= n_matched or width == len(POP_BINS) - 1:
                    break
            picked = np.concatenate([picked, rng.choice(near, size=min(n_matched, len(near)), replace=False)])
        return picked.astype(int)

    splits = {name: [] for names in SPLIT_OF.values() for name in names}
    dropped = Counter()
    qid = 0
    for user, g in events.groupby("AuthorId", sort=False):
        before = g["DateSubmitted"].to_numpy() < CUTOFF
        rows = [row_of[r] for r in g["RecipeId"]]
        ratings = g["Rating"].tolist()
        n_pre = int(before.sum())
        if n_pre < MIN_HISTORY:
            continue
        targets = []  # (split, position of the target, own rating counted in the popularity features?)
        if n_pre < len(rows):
            targets.append(("test", n_pre, False))  # first liked recipe after the cutoff
        if n_pre > MIN_HISTORY:
            targets.append(("valid", n_pre - 1, True))
            targets += [("train", t, True) for t in range(MIN_HISTORY, n_pre - 1)][-MAX_TRAIN_TARGETS_PER_USER:]
        seen = reviewed_by[user]
        for split, t, own_counted in targets:
            history = rows[:min(t, n_pre)]
            usage = Counter(i for h in history for i in core_lists[h])
            k = int(rng.integers(PANTRY_SIZE[0], PANTRY_SIZE[1] + 1))
            pantry = [i for i, _ in usage.most_common(k)]
            target = rows[t]
            pantry_vec = rec._vector(pantry, rec.ing_index)
            uses_pantry = (rec.core_m @ pantry_vec) >= 1
            if not (eligible_static[target] and uses_pantry[target]):
                dropped[split] += 1
                continue
            pool = np.flatnonzero(eligible_static & uses_pantry)
            pool = pool[~np.isin(pool, list(seen))]
            own_rating = ratings[t] if own_counted else 0  # leave the user's own review out
            target_bin = np.digitize(fb.n_rated[target] - (own_rating > 0), POP_BINS[1:-1])
            liked = history[-MAX_LIKED:]
            for name in SPLIT_OF[split]:
                (n_random, n_matched), = NEGATIVES[name]
                cand = np.concatenate([[target], sample(pool, target_bin, n_random, n_matched)])
                own = np.zeros(len(cand))
                own[0] = own_rating
                feats = fb.build(cand, pantry, liked_idx=liked, own_ratings=own)
                feats.insert(0, "label", (np.arange(len(cand)) == 0).astype(int))
                feats.insert(0, "recipe_row", cand)
                feats.insert(0, "qid", qid)
                feats.insert(0, "user", user)
                splits[name].append(feats)
                qid += 1

    for name, parts in splits.items():
        data = pd.concat(parts, ignore_index=True)
        data.to_parquet(PROCESSED / f"ltr_{name}.parquet", index=False)
        split = next(s for s, names in SPLIT_OF.items() if name in names)
        pos, neg = data[data["label"] == 1]["log_reviews"].median(), data[data["label"] == 0]["log_reviews"].median()
        print(f"{name}: {data['qid'].nunique():,} queries, {len(data):,} rows; median reviews true "
              f"{np.expm1(pos):.0f} vs others {np.expm1(neg):.0f} (dropped {dropped[split]:,} whose target "
              f"doesn't use the simulated pantry)")
    print(f"done in {time.time() - t0:.0f}s")


if __name__ == "__main__":
    main()
