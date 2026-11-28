"""Step 1 - Audit the Food.com recipes.csv.

Answers: how many recipes, how complete each field is, whether ingredient
quantities line up with ingredient names, what times/calories look like, and
how many recipes could realistically go into the Nutromi catalog.

Run from the project folder:
    .venv/Scripts/python scripts/01_audit_recipes.py

Outputs:
    reports/audit_report.md                 human-readable summary
    data/processed/recipes_parsed.parquet   parsed copy used by the next steps
    data/processed/ingredient_frequency.csv every ingredient name and how often it appears
"""

import sys
import time
from collections import Counter
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from nutromi.parsing import parse_duration_minutes, parse_quantity, parse_r_vector  # noqa: E402

RAW = ROOT / "data" / "raw" / "recipes.csv"
PROCESSED = ROOT / "data" / "processed"
REPORT = ROOT / "reports" / "audit_report.md"

NUTRITION_COLS = [
    "Calories", "FatContent", "SaturatedFatContent", "CholesterolContent", "SodiumContent",
    "CarbohydrateContent", "FiberContent", "SugarContent", "ProteinContent",
]


def pct(part, whole):
    return f"{100 * part / whole:.1f}%" if whole else "n/a"


def main():
    t0 = time.time()
    print(f"Reading {RAW} ...")
    df = pd.read_csv(RAW, low_memory=False)
    n = len(df)
    print(f"  {n:,} rows in {time.time() - t0:.0f}s. Parsing list and time columns ...")

    df["ingredients"] = df["RecipeIngredientParts"].map(parse_r_vector)
    df["quantities_raw"] = df["RecipeIngredientQuantities"].map(parse_r_vector)
    df["keywords"] = df["Keywords"].map(parse_r_vector)
    df["instructions"] = df["RecipeInstructions"].map(parse_r_vector)
    for col in ("TotalTime", "PrepTime", "CookTime"):
        df[col.replace("Time", "_min").lower()] = df[col].map(parse_duration_minutes)

    df["ingredients"] = df["ingredients"].map(lambda xs: [x.strip().lower() for x in xs if x])
    df["n_ingredients"] = df["ingredients"].map(len)
    df["n_quantities"] = df["quantities_raw"].map(len)
    df["aligned"] = (df["n_ingredients"] == df["n_quantities"]) & (df["n_ingredients"] > 0)
    df["quantities"] = df["quantities_raw"].map(lambda xs: [parse_quantity(x) for x in xs])
    df["qty_parse_rate"] = df["quantities"].map(
        lambda xs: sum(q is not None for q in xs) / len(xs) if xs else 0.0
    )
    df["calories_per_serving"] = df["Calories"]  # Food.com nutrition fields are per serving

    lines = ["# Food.com recipes.csv audit", ""]
    lines += [f"- File: `data/raw/recipes.csv` ({RAW.stat().st_size / 1e6:.0f} MB)",
              f"- Audit run: {time.strftime('%Y-%m-%d %H:%M')}", ""]

    # ---- size and duplicates
    lines += ["## Size and duplicates", "",
              f"- Recipes: **{n:,}**",
              f"- Duplicate RecipeId: {df['RecipeId'].duplicated().sum():,}",
              f"- Duplicate recipe names (same name, different id): {df['Name'].str.lower().duplicated().sum():,}",
              ""]

    # ---- completeness
    lines += ["## Field completeness", "", "| Field | Present | % |", "|---|---:|---:|"]
    checks = {
        "Name": df["Name"].notna(),
        "Ingredient names": df["n_ingredients"] > 0,
        "Ingredient quantities": df["n_quantities"] > 0,
        "Quantities aligned with names": df["aligned"],
        "All quantities parseable (aligned recipes)": df["aligned"] & (df["qty_parse_rate"] == 1),
        "TotalTime": df["total_min"].notna(),
        "PrepTime": df["prep_min"].notna(),
        "CookTime": df["cook_min"].notna(),
        "RecipeServings": df["RecipeServings"].notna(),
        "Calories": df["Calories"].notna(),
        "Protein/Carbs/Fat all present": df[["ProteinContent", "CarbohydrateContent", "FatContent"]].notna().all(axis=1),
        "Instructions": df["instructions"].map(len) > 0,
        "RecipeCategory": df["RecipeCategory"].notna(),
        "Keywords": df["keywords"].map(len) > 0,
        "AggregatedRating": df["AggregatedRating"].notna(),
        "Images": df["Images"].notna() & (df["Images"] != "character(0)"),
    }
    for label, mask in checks.items():
        lines.append(f"| {label} | {int(mask.sum()):,} | {pct(mask.sum(), n)} |")
    lines.append("")

    # ---- alignment detail
    mis = df[(df["n_ingredients"] > 0) & ~df["aligned"]]
    lines += ["## Quantity / ingredient alignment", "",
              f"- Recipes where the number of quantities differs from the number of ingredient names: "
              f"**{len(mis):,}** ({pct(len(mis), n)})",
              f"- Of those, more quantities than names: {(mis['n_quantities'] > mis['n_ingredients']).sum():,}; "
              f"fewer: {(mis['n_quantities'] < mis['n_ingredients']).sum():,}",
              "- Cause (checked by hand): when counts differ, Food.com **dropped ingredient names** "
              "(e.g. Biryani lists no ginger/cinnamon although the instructions use them). A misaligned "
              "recipe would look like it needs fewer ingredients than it does, so **only aligned recipes "
              "go into the catalog**.",
              "- Note: quantities have **no unit column**. `RecipeIngredientParts` holds names only "
              "(e.g. `blueberries`), so units like cup/tbsp are lost. Grams can't be computed reliably "
              "from this dataset alone, which is why we use the built-in per-serving nutrition for the MVP.",
              ""]

    # ---- time
    t = df["total_min"].dropna()
    lines += ["## Total time (minutes)", "",
              f"- Median: {t.median():.0f} · 75th pct: {t.quantile(.75):.0f} · 95th pct: {t.quantile(.95):.0f}",
              f"- ≤ 15 min: {pct((t <= 15).sum(), len(t))} · ≤ 30 min: {pct((t <= 30).sum(), len(t))} · "
              f"≤ 60 min: {pct((t <= 60).sum(), len(t))}",
              f"- 0 min or > 24 h (suspicious): {((t == 0) | (t > 1440)).sum():,}", ""]

    # ---- nutrition
    lines += ["## Nutrition per serving", "", "| Field | Median | 5th pct | 95th pct | Zero | > 95th×3 |",
              "|---|---:|---:|---:|---:|---:|"]
    for col in ["Calories", "ProteinContent", "CarbohydrateContent", "FatContent", "SodiumContent"]:
        s = df[col].dropna()
        q95 = s.quantile(.95)
        lines.append(f"| {col} | {s.median():.1f} | {s.quantile(.05):.1f} | {q95:.1f} | "
                     f"{(s == 0).sum():,} | {(s > q95 * 3).sum():,} |")
    srv = df["RecipeServings"].dropna()
    lines += ["", f"- Servings: median {srv.median():.0f}, 1–12 servings: {pct(srv.between(1, 12).sum(), len(srv))}",
              "- Sanity check: does kcal ≈ 4·protein + 4·carbs + 9·fat?"]
    macro = df[["Calories", "ProteinContent", "CarbohydrateContent", "FatContent"]].dropna()
    macro = macro[macro["Calories"] > 50]
    est = 4 * macro["ProteinContent"] + 4 * macro["CarbohydrateContent"] + 9 * macro["FatContent"]
    ratio = est / macro["Calories"]
    lines += [f"  - Within ±20%: **{pct(ratio.between(.8, 1.2).sum(), len(ratio))}** of recipes "
              f"(median ratio {ratio.median():.2f})", ""]

    # ---- ingredients
    counter = Counter(ing for ings in df["ingredients"] for ing in ings)
    total_mentions = sum(counter.values())
    freq = pd.DataFrame(counter.most_common(), columns=["ingredient", "count"])
    freq["share"] = freq["count"] / total_mentions
    freq["cumulative_share"] = freq["share"].cumsum()
    lines += ["## Ingredients", "",
              f"- Unique ingredient names: **{len(freq):,}**",
              f"- Ingredients per recipe: median {df['n_ingredients'].median():.0f}, "
              f"95th pct {df['n_ingredients'].quantile(.95):.0f}"]
    for k in (100, 200, 500, 1000):
        lines.append(f"- Top {k} names cover {freq['cumulative_share'].iloc[min(k, len(freq)) - 1] * 100:.1f}% "
                     f"of all ingredient mentions")
    lines += ["", "Top 40:", "", "| # | Ingredient | Recipes |", "|---:|---|---:|"]
    for i, row in freq.head(40).iterrows():
        lines.append(f"| {i + 1} | {row['ingredient']} | {row['count']:,} |")
    lines.append("")

    # ---- categories
    lines += ["## Top categories", "", "| Category | Recipes |", "|---|---:|"]
    for cat, c in df["RecipeCategory"].value_counts().head(20).items():
        lines.append(f"| {cat} | {c:,} |")
    lines.append("")

    # ---- catalog candidates
    # Only sanity checks that remove broken data. Time, budget and nutrition preferences are
    # applied per request by the recommender, not here (desserts, drinks, sauces and breads stay).
    candidate = (
        df["aligned"]
        & (df["qty_parse_rate"] == 1)
        & df["total_min"].between(1, 24 * 60)
        & df["n_ingredients"].between(2, 30)
        & (df["RecipeServings"].isna() | (df["RecipeServings"] >= 1))  # missing servings is allowed
        & df["calories_per_serving"].between(0, 3000)
        & df[["ProteinContent", "CarbohydrateContent", "FatContent"]].notna().all(axis=1)
        & (df["instructions"].map(len) > 0)
    )
    rated = candidate & (df["ReviewCount"].fillna(0) >= 1)
    lines += ["## Catalog candidates (go/no-go)", "",
              "A recipe qualifies if (sanity checks only): quantities aligned and parseable, "
              "1 min–24 h total time, 2–30 ingredients, servings missing or ≥ 1, 0–3000 kcal/serving, "
              "macros present, has instructions.", "",
              f"- Qualifying recipes: **{int(candidate.sum()):,}** ({pct(candidate.sum(), n)})",
              f"- ...with at least one review: **{int(rated.sum()):,}**",
              f"- Target for the MVP catalog: 3,000–10,000 → "
              f"{'**GO** — enough candidates' if rated.sum() >= 10000 else '**CHECK** — fewer than 10k'}",
              ""]

    # ---- manual check sample
    sample = df[candidate].sample(8, random_state=42)
    lines += ["## Random sample for manual alignment check", ""]
    for _, r in sample.iterrows():
        pairs = ", ".join(f"{q} {i}" for q, i in zip(r["quantities_raw"], r["ingredients"]))
        lines.append(f"- **{r['Name']}** (id {r['RecipeId']}, {r['total_min']:.0f} min, "
                     f"{r['calories_per_serving']:.0f} kcal): {pairs}")
    lines.append("")

    REPORT.write_text("\n".join(lines), encoding="utf-8")
    freq.to_csv(PROCESSED / "ingredient_frequency.csv", index=False)

    keep = ["RecipeId", "Name", "RecipeCategory", "keywords", "ingredients", "quantities_raw", "quantities",
            "n_ingredients", "aligned", "qty_parse_rate", "total_min", "prep_min", "cook_min",
            "RecipeServings", "AggregatedRating", "ReviewCount", *NUTRITION_COLS, "instructions"]
    out = df[keep].copy()
    out["quantities"] = out["quantities"].map(lambda xs: [float("nan") if q is None else q for q in xs])
    out["quantities_raw"] = out["quantities_raw"].map(lambda xs: ["" if q is None else q for q in xs])
    out["is_candidate"] = candidate
    out.to_parquet(PROCESSED / "recipes_parsed.parquet", index=False)

    print(f"Done in {time.time() - t0:.0f}s")
    print(f"  report   -> {REPORT.relative_to(ROOT)}")
    print(f"  parsed   -> data/processed/recipes_parsed.parquet")
    print(f"  ingr.    -> data/processed/ingredient_frequency.csv")


if __name__ == "__main__":
    main()
