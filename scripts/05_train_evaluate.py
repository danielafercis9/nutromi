"""Step 5b - Train the learning-to-rank model and compare it with the baseline.

Every method ranks the SAME test lists (1 recipe the user really chose + 99 others that pass the
API's filters), in two situations:
- known user: the request includes the user's liked recipes (taste features on)
- new user:   pantry only (taste features off)

Methods: random, most reviewed, TF-IDF content-based, rule baseline (step 4 formula), XGBoost
LambdaMART ranker, and ablations (ranker retrained without one feature group).

Run:  .venv/Scripts/python scripts/05_train_evaluate.py
Out:  models/ltr_v1.json, models/ltr_v1_meta.json, reports/evaluation_report.md
"""

import json
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd
import xgboost as xgb

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from nutromi.features import FEATURE_GROUPS, FEATURES, drop_taste  # noqa: E402
from nutromi.recommender import (BASELINE_WEIGHTS, COST_REFERENCE_USD, LTR_ML_SHARE,  # noqa: E402
                                 PANTRY_USE_SHARE)

SERVED = f"Served ltr = {LTR_ML_SHARE:.0%} ranker + {1 - LTR_ML_SHARE:.0%} rule"
MIX_SHARES = (0.0, 0.3, 0.5, 0.7, 1.0)

PROCESSED = ROOT / "data" / "processed"
MODELS = ROOT / "models"
REPORT = ROOT / "reports" / "evaluation_report.md"
MODEL_VERSION = "ltr_v1"
SEED = 42
TASTE_DROPOUT = 0.3  # share of training queries shown without liked recipes (so the model also serves new users)
PARAMS = dict(objective="rank:ndcg", eval_metric="ndcg@5", n_estimators=1500, learning_rate=0.1, max_depth=6,
              min_child_weight=5, subsample=0.8, colsample_bytree=0.8, tree_method="hist",
              early_stopping_rounds=200, random_state=SEED)  # validation dips for ~50 trees before rising


def with_dropout(data, share, rng):
    q = data["qid"].unique()
    drop_q = set(rng.choice(q, size=int(share * len(q)), replace=False))
    mask = data["qid"].isin(drop_q).to_numpy()
    out = data.copy()
    out.loc[mask, FEATURE_GROUPS["taste"]] = 0.0
    return out


def train(train_df, valid_df, features):
    model = xgb.XGBRanker(**PARAMS)
    model.fit(train_df[features], train_df["label"], qid=train_df["qid"],
              eval_set=[(valid_df[features], valid_df["label"])], eval_qid=[valid_df["qid"]], verbose=False)
    return model


def baseline_score(f):
    """Step-4 formula without a goal (simulated requests have none)."""
    w = BASELINE_WEIGHTS
    cov = (1 - PANTRY_USE_SHARE) * f["coverage"] + PANTRY_USE_SHARE * f["pantry_use"]
    cost = np.clip(1 - f["missing_cost"] / COST_REFERENCE_USD, 0, 1)
    rating = (f["bayes_rating"] - 1) / 4
    return ((w["coverage"] * cov + w["cost"] * cost + w["rating"] * rating)
            / (w["coverage"] + w["cost"] + w["rating"])).to_numpy()


def target_ranks(data, scores, rng):
    """1-based rank of the true recipe in each list (ties broken at random)."""
    s = scores + rng.uniform(0, 1e-9, len(scores))
    frame = pd.DataFrame({"qid": data["qid"].to_numpy(), "label": data["label"].to_numpy(), "s": s})
    frame["rank"] = frame.groupby("qid")["s"].rank(ascending=False, method="first")
    return frame.loc[frame["label"] == 1, "rank"].to_numpy()


def metrics(data, scores, rng):
    r = target_ranks(data, scores, rng)
    top = data.assign(s=scores + rng.uniform(0, 1e-9, len(scores)))
    top = top[top.groupby("qid")["s"].rank(ascending=False, method="first") <= 5]
    return {
        "NDCG@5": float(np.mean(np.where(r <= 5, 1 / np.log2(r + 1), 0))),
        "Recall@5": float(np.mean(r <= 5)),
        "MRR": float(np.mean(1 / r)),
        "top5 distinct recipes": int(top["recipe_row"].nunique()),
        "top5 avg missing $": float(top["missing_cost"].mean()),
        "top5 avg coverage": float(top["coverage"].mean()),
        "_ndcg_per_query": np.where(r <= 5, 1 / np.log2(r + 1), 0),
    }


def per_query_minmax(scores, qid):
    g = pd.Series(scores).groupby(np.asarray(qid))
    lo, hi = g.transform("min").to_numpy(), g.transform("max").to_numpy()
    return np.where(hi > lo, (scores - lo) / np.where(hi > lo, hi - lo, 1), 0.5)


def mix(ml, rule, qid, share):
    """Same mix as the API: share x ranker + (1 - share) x rule, both scaled 0..1 within each list."""
    return share * per_query_minmax(ml, qid) + (1 - share) * per_query_minmax(rule, qid)


def median_reviews(data, label):
    return float(np.expm1(data.loc[data["label"] == label, "log_reviews"].median()))


def bootstrap_diff(a, b, rng, n=2000):
    idx = rng.integers(0, len(a), (n, len(a)))
    d = (a[idx] - b[idx]).mean(axis=1)
    return float(np.mean(a - b)), float(np.percentile(d, 2.5)), float(np.percentile(d, 97.5))


def main():
    t0 = time.time()
    rng = np.random.default_rng(SEED)
    train_df = pd.read_parquet(PROCESSED / "ltr_train.parquet")
    valid_df = pd.read_parquet(PROCESSED / "ltr_valid.parquet")
    tests = {"popularity-matched": pd.read_parquet(PROCESSED / "ltr_test_matched.parquet"),
             "random": pd.read_parquet(PROCESSED / "ltr_test_random.parquet")}
    test_df = tests["popularity-matched"]
    train_d = with_dropout(train_df, TASTE_DROPOUT, rng)
    valid_d = with_dropout(valid_df, 0.5, rng)
    scenarios = {f"{t} · {u}": (d if u == "known user" else drop_taste(d))
                 for t, d in tests.items() for u in ("known user", "new user")}

    model = train(train_d, valid_d, FEATURES)
    print(f"full model: best iteration {model.best_iteration} ({time.time() - t0:.0f}s)")

    seen_targets = set(train_df.loc[train_df["label"] == 1, "recipe_row"]) | \
        set(valid_df.loc[valid_df["label"] == 1, "recipe_row"])
    scores_by_scen = {}
    results = {}
    for scen, data in scenarios.items():
        content = data["pantry_tfidf_sim"] + data["profile_sim_mean"]
        methods = {
            "Random": rng.uniform(size=len(data)),
            "Most reviewed": data["log_reviews"].to_numpy(),
            "TF-IDF content-based": content.to_numpy(),
            "Rule baseline (step 4)": baseline_score(data),
            f"XGBoost ranker ({MODEL_VERSION})": model.predict(data[FEATURES]),
        }
        methods[SERVED] = mix(methods[f"XGBoost ranker ({MODEL_VERSION})"], methods["Rule baseline (step 4)"],
                              data["qid"], LTR_ML_SHARE)
        results[scen] = {name: metrics(data, s, rng) for name, s in methods.items()}
        scores_by_scen[scen] = methods

    ablations = {}
    for group in FEATURE_GROUPS:
        feats = [f for f in FEATURES if f not in FEATURE_GROUPS[group]]
        m = train(train_d, valid_d, feats)
        ablations[group] = {scen: metrics(data, m.predict(data[feats]), rng)
                            for scen, data in scenarios.items()}
        print(f"without {group}: done ({time.time() - t0:.0f}s)")

    # ------------------------------------------------------------------ save model
    MODELS.mkdir(exist_ok=True)
    model.save_model(MODELS / f"{MODEL_VERSION}.json")
    ltr_name = f"XGBoost ranker ({MODEL_VERSION})"
    summary = {s: {k: round(v, 4) for k, v in results[s][ltr_name].items() if not k.startswith("_")}
               for s in scenarios}
    meta = {"model_version": MODEL_VERSION, "served_ml_share": LTR_ML_SHARE, "features": FEATURES, "trained": time.strftime("%Y-%m-%d %H:%M"),
            "best_iteration": int(model.best_iteration), "params": PARAMS, "taste_dropout": TASTE_DROPOUT,
            "test_metrics": summary}
    (MODELS / f"{MODEL_VERSION}_meta.json").write_text(json.dumps(meta, indent=2), encoding="utf-8")

    # ------------------------------------------------------------------ report
    def fmt_table(rows):
        out = ["| Method | NDCG@5 | Recall@5 | MRR | distinct top-5 recipes | avg missing $ (top 5) |",
               "|---|---:|---:|---:|---:|---:|"]
        for name, m in rows.items():
            out.append(f"| {name} | {m['NDCG@5']:.3f} | {m['Recall@5']:.3f} | {m['MRR']:.3f} | "
                       f"{m['top5 distinct recipes']:,} | {m['top5 avg missing $']:.2f} |")
        return out

    nq = {s: d["qid"].nunique() for s, d in [("train", train_df), ("valid", valid_df), ("test", test_df)]}
    lines = ["# Nutromi recommender: evaluation", "", f"- Built: {time.strftime('%Y-%m-%d %H:%M')}",
             f"- Queries: train {nq['train']:,} · validation {nq['valid']:,} · test {nq['test']:,} users "
             f"(one test query per user: their first liked recipe after the 2010-01-01 cutoff; training uses only earlier data)",
             "- Each test list: the recipe the user really chose + 99 recipes they never reviewed that pass the "
             "API's filters (uses ≥ 1 pantry main ingredient, ≥ 2 main ingredients, not a sauce).",
             "- Two test types with the same users and pantries:",
             "  - **popularity-matched** (main result): the 99 other recipes have about as many reviews as the "
             "true one, so 'pick the most reviewed' can't win. Measures whether a method finds what fits the user.",
             f"  - **random**: the 99 others are random. The true recipe has a median of "
             f"{median_reviews(tests['random'], 1):.0f} reviews vs {median_reviews(tests['random'], 0):.0f} for the "
             "others, so popularity alone is very strong here (known popularity bias of sampled evaluation).",
             "- Pantry = the user's most-used main ingredients in their earlier recipes. Popularity features "
             "leave the user's own review out. Training lists mix random and popularity-matched negatives.",
             f"- Model: XGBoost LambdaMART (`rank:ndcg`), {model.best_iteration + 1} trees "
             f"(early stopping on validation NDCG@5), {len(FEATURES)} features.",
             "- Random chance: Recall@5 = 0.05, NDCG@5 ≈ 0.03.", ""]
    for scen in scenarios:
        test_type, user = scen.split(" · ")
        lines += [f"## {test_type.capitalize()} test · {user}" +
                  (" (request includes liked recipes)" if user == "known user" else " (pantry only)"), ""]
        lines += fmt_table({k: v for k, v in results[scen].items()})
        a = results[scen][ltr_name]["_ndcg_per_query"]
        served = results[scen][SERVED]["_ndcg_per_query"]
        for label, x, other in (("Ranker", a, "Rule baseline (step 4)"), ("Ranker", a, "Most reviewed"),
                                ("Served mix", served, "Rule baseline (step 4)")):
            d, lo, hi = bootstrap_diff(x, results[scen][other]["_ndcg_per_query"], rng)
            lines += ["", f"{label} − {other} NDCG@5: **{d:+.3f}** (95% bootstrap CI {lo:+.3f} to {hi:+.3f})"]
        lines.append("")

    ml_name = f"XGBoost ranker ({MODEL_VERSION})"
    lines += ["## Trade-off: ranker vs pantry fit", "",
              "The ranker alone learned what Food.com users choose, where pantry fit barely matters, so its top "
              "recipes often need several ingredients you don't have. The API mixes it with the rule score. "
              f"Served mix: **{LTR_ML_SHARE:.0%} ranker** (agreed trade-off).", "",
              "| Ranker share | NDCG@5 matched · known | NDCG@5 matched · new | NDCG@5 random · known | "
              "top-5 ingredients on hand | top-5 cost to buy $ |", "|---:|---:|---:|---:|---:|---:|"]
    for share in MIX_SHARES:
        row = {}
        for scen in ("popularity-matched · known user", "popularity-matched · new user", "random · known user"):
            data, sc = scenarios[scen], scores_by_scen[scen]
            row[scen] = metrics(data, mix(sc[ml_name], sc["Rule baseline (step 4)"], data["qid"], share), rng)
        k = row["popularity-matched · known user"]
        lines.append(f"| {share:.0%} | {k['NDCG@5']:.3f} | {row['popularity-matched · new user']['NDCG@5']:.3f} | "
                     f"{row['random · known user']['NDCG@5']:.3f} | {k['top5 avg coverage']:.0%} | "
                     f"{k['top5 avg missing $']:.2f} |")
    lines.append("")

    lines += ["## Recipes seen in training vs new recipes (NDCG@5)", "",
              "'Seen' = the recipe the user chose after the cutoff was also chosen by someone in the training "
              "period. The ranker can learn such recipes are liked by active users (collaborative signal, only "
              "from past data). 'New' = nobody chose it in training, so only general features help.", ""]
    for scen, data in scenarios.items():
        targets = data[data["label"] == 1]
        is_seen = targets["recipe_row"].isin(seen_targets).to_numpy()
        lines += [f"**{scen}** (seen {is_seen.sum():,} · new {(~is_seen).sum():,})", "",
                  "| Method | Seen | New |", "|---|---:|---:|"]
        for name, s in scores_by_scen[scen].items():
            per_q = results[scen][name]["_ndcg_per_query"]
            lines.append(f"| {name} | {per_q[is_seen].mean():.3f} | {per_q[~is_seen].mean():.3f} |")
        lines.append("")

    cols = list(scenarios)
    lines += ["## Ablation: ranker retrained without one feature group (NDCG@5)", "",
              "| Removed group | " + " | ".join(cols) + " |", "|---|" + "---:|" * len(cols),
              "| (none, full model) | " + " | ".join(f"{results[c][ltr_name]['NDCG@5']:.3f}" for c in cols) + " |"]
    for group, m in ablations.items():
        lines.append(f"| {group} ({', '.join(FEATURE_GROUPS[group][:3])}…) | "
                     + " | ".join(f"{m[c]['NDCG@5']:.3f}" for c in cols) + " |")

    gain = model.get_booster().get_score(importance_type="gain")
    total = sum(gain.values())
    lines += ["", "## Feature importance (share of total gain)", "", "| Feature | Group | Gain |", "|---|---|---:|"]
    group_of = {f: g for g, fs in FEATURE_GROUPS.items() for f in fs}
    for f, g in sorted(gain.items(), key=lambda kv: -kv[1])[:15]:
        lines.append(f"| {f} | {group_of[f]} | {100 * g / total:.1f}% |")

    lines += ["", "## Limitations", "",
              "- The pantry is simulated from each user's history; real Nutromi pantries may differ.",
              "- Popularity features count only reviews before the cutoff; the live API uses all reviews.",
              "- Reviews have no nutrition goal or budget: the ranker doesn't learn them. In the API, a goal is "
              "mixed in afterwards (75% ranker + 25% goal score, same weight as the baseline); budget and time "
              "are hard filters for both.",
              "- Food.com users are mostly from the US; tastes and costs in Ecuador may differ. The interactions "
              "the app logs (`POST /interactions`) can be used to retrain on Nutromi users."]
    REPORT.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"-> {REPORT.relative_to(ROOT)}, models/{MODEL_VERSION}.json ({time.time() - t0:.0f}s)")


if __name__ == "__main__":
    main()
