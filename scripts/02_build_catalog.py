"""Step 2 - Build the Nutromi recipe catalog.

Takes the parsed recipes from step 1, keeps the audit "candidates", removes
non-food categories (Bath/Beauty, Homeopathy/Remedies), maps every ingredient to the
canonical dictionary (data/reference/ingredients.csv) and keeps only recipes
whose ingredients are ALL recognized. That way pantry matching, allergen
filters and vegetarian/vegan flags are never based on an unknown ingredient.

Run:
    .venv/Scripts/python scripts/02_build_catalog.py

Outputs:
    data/processed/catalog.parquet             one row per recipe (what the recommender uses)
    data/processed/recipe_ingredients.parquet  one row per recipe-ingredient
    reports/catalog_report.md                  coverage, flags, top unmapped names, top ingredients
"""

import sys
import time
from collections import Counter
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from nutromi.ingredients import ALLERGENS, IngredientMatcher  # noqa: E402
from nutromi.meal_type import MEAL_TYPES, meal_type  # noqa: E402
from nutromi.title_flags import title_flags  # noqa: E402

PROCESSED = ROOT / "data" / "processed"
REPORT = ROOT / "reports" / "catalog_report.md"

# Desserts, drinks, sauces and breads all stay (a dessert can be the meal; a date needs
# a sauce and a drink). Only categories that are not food at all are removed.
EXCLUDED_CATEGORIES = {"Bath/Beauty", "Homeopathy/Remedies"}
# pet food ("Tuna 'n Egg Casserole for Cats", "Peanut Butter Dog Biscuits")
PET_TITLE = (r"\b(?:for (?:cats?|dogs?|pets?|puppies|kitty|kitties|birds?|horses?)|dog (?:treats?|biscuits?|food|"
             r"cookies)|cat (?:treats?|food)|doggie|doggy|canine|feline|pupcakes?|pet treats?)\b")


def pct(part, whole):
    return f"{100 * part / whole:.1f}%" if whole else "n/a"


def main():
    t0 = time.time()
    matcher = IngredientMatcher()
    df = pd.read_parquet(PROCESSED / "recipes_parsed.parquet")
    df = df[df["is_candidate"]].copy()
    n_candidates = len(df)

    is_food = ~df["RecipeCategory"].isin(EXCLUDED_CATEGORIES) & ~df["Name"].str.contains(PET_TITLE, case=False,
                                                                                         regex=True, na=False)
    excluded_by_category = int((~is_food).sum())
    df = df[is_food].copy()

    # ---- map ingredients (long table)
    rows = []
    for rid, names, q_raw, q in zip(df["RecipeId"], df["ingredients"], df["quantities_raw"], df["quantities"]):
        for pos, (name, qr, qv) in enumerate(zip(names, q_raw, q)):
            rows.append((rid, pos, name, qr, qv, matcher.match(name)))
    long = pd.DataFrame(rows, columns=["RecipeId", "position", "raw_name", "quantity_raw", "quantity",
                                       "ingredient_id"])

    coverage = long.groupby("RecipeId")["ingredient_id"].apply(lambda s: s.notna().mean())
    df["mapping_coverage"] = df["RecipeId"].map(coverage)
    fully_mapped = df["mapping_coverage"] == 1.0

    unmapped_counts = Counter(long.loc[long["ingredient_id"].isna(), "raw_name"])
    mention_coverage = long["ingredient_id"].notna().mean()

    catalog = df[fully_mapped].copy()
    long = long[long["RecipeId"].isin(catalog["RecipeId"])].copy()

    # ---- recipe-level features from canonical ingredients
    ing = matcher.ingredients
    grouped = long.groupby("RecipeId")["ingredient_id"].apply(lambda s: list(dict.fromkeys(s)))
    catalog["ingredient_ids"] = catalog["RecipeId"].map(grouped)
    catalog["n_unique_ingredients"] = catalog["ingredient_ids"].map(len)
    catalog["core_ingredient_ids"] = catalog["ingredient_ids"].map(
        lambda ids: [i for i in ids if not ing[i].assumed_available and ing[i].group != "herb_spice"]
    )
    catalog["n_core_ingredients"] = catalog["core_ingredient_ids"].map(len)
    catalog["allergens"] = catalog["ingredient_ids"].map(
        lambda ids: sorted(set().union(*(ing[i].allergens for i in ids)))
    )
    catalog["is_vegetarian"] = catalog["ingredient_ids"].map(lambda ids: not any(ing[i].is_meat for i in ids))
    catalog["is_vegan"] = catalog["ingredient_ids"].map(lambda ids: not any(ing[i].is_animal for i in ids))

    # Safety net: Food.com sometimes drops the main ingredient from the list ("Rib Eye Steak With Paprika
    # Rub" lists only the rub). Meat / seafood / allergen words in the title also count (see title_flags.py).
    flags = [title_flags(name) for name in catalog["Name"]]
    before = (catalog["is_vegetarian"].sum(), catalog["is_vegan"].sum())
    catalog["allergens"] = [sorted(set(a) | f[0]) for a, f in zip(catalog["allergens"], flags)]
    catalog["is_vegetarian"] &= pd.Series([not f[1] for f in flags], index=catalog.index)
    catalog["is_vegan"] &= pd.Series([not f[2] for f in flags], index=catalog.index)
    title_changes = (int(before[0] - catalog["is_vegetarian"].sum()), int(before[1] - catalog["is_vegan"].sum()))
    catalog["meal_type"] = [meal_type(c, k) for c, k in zip(catalog["RecipeCategory"], catalog["keywords"])]
    catalog = catalog.rename(columns={
        "RecipeId": "recipe_id", "Name": "name", "RecipeCategory": "category", "RecipeServings": "servings",
        "AggregatedRating": "rating", "ReviewCount": "review_count", "Calories": "kcal",
        "ProteinContent": "protein_g", "CarbohydrateContent": "carbs_g", "FatContent": "fat_g",
        "FiberContent": "fiber_g", "SugarContent": "sugar_g", "SodiumContent": "sodium_mg",
    })
    # Without a servings count, Food.com nutrition looks like the whole recipe/batch, not one serving.
    # These recipes can still be recommended, but the nutrition goal must not score them.
    catalog["nutrition_reliable"] = catalog["servings"].notna()
    keep = ["recipe_id", "name", "meal_type", "category", "keywords", "total_min", "prep_min", "cook_min", "servings",
            "rating", "review_count", "kcal", "protein_g", "carbs_g", "fat_g", "fiber_g", "sugar_g",
            "sodium_mg", "nutrition_reliable", "ingredient_ids", "core_ingredient_ids", "n_unique_ingredients",
            "n_core_ingredients", "allergens", "is_vegetarian", "is_vegan", "instructions"]
    catalog = catalog[keep].reset_index(drop=True)
    catalog["review_count"] = catalog["review_count"].fillna(0).astype(int)
    catalog["servings"] = catalog["servings"].astype("Int64")  # missing stays <NA>: no cost per serving
    long = long.rename(columns={"RecipeId": "recipe_id"})

    catalog.to_parquet(PROCESSED / "catalog.parquet", index=False)
    long.to_parquet(PROCESSED / "recipe_ingredients.parquet", index=False)

    # ---- report
    n = len(catalog)
    rel = catalog[catalog["nutrition_reliable"]]
    lines =["# Nutromi recipe catalog", "", f"- Built: {time.strftime('%Y-%m-%d %H:%M')}",
             f"- Ingredient dictionary: {len(ing)} canonical ingredients "
             f"(`data/reference/ingredients.csv`)", "",
             "## Funnel", "", "| Step | Recipes |", "|---|---:|",
             f"| Audit candidates (step 1) | {n_candidates:,} |",
             f"| Removed: not food (Bath/Beauty, Homeopathy/Remedies, pet food) | −{excluded_by_category:,} |",
             f"| Food recipes | {len(df):,} |",
             f"| **All ingredients recognized → catalog** | **{n:,}** |", "",
             f"- Ingredient mentions recognized: **{pct(mention_coverage, 1)}**",
             f"- Catalog recipes with ≥1 review: {(catalog['review_count'] > 0).sum():,}", "",
             "## Meal types", "", "| Type | Recipes | % |", "|---|---:|---:|",
             *[f"| {t} | {(catalog['meal_type'] == t).sum():,} | {pct((catalog['meal_type'] == t).sum(), n)} |"
               for t in MEAL_TYPES],
             "", f"- Recipes without a servings count (cost per serving left blank, nutrition flagged "
             f"`nutrition_reliable = False` and skipped by the nutrition goal): "
             f"{catalog['servings'].isna().sum():,} ({pct(catalog['servings'].isna().sum(), n)})", "",
             "## Catalog profile", "",
             f"- Vegetarian: {pct(catalog['is_vegetarian'].sum(), n)} · Vegan: {pct(catalog['is_vegan'].sum(), n)}",
             f"- Title safety net (meat/animal/allergen words in the recipe name): {title_changes[0]:,} recipes "
             f"lost the vegetarian label, {title_changes[1]:,} lost the vegan label",
             f"- Total time: median {catalog['total_min'].median():.0f} min · "
             f"≤ 30 min: {pct((catalog['total_min'] <= 30).sum(), n)}",
             f"- Core ingredients per recipe (excluding salt/pepper/water and spices): median "
             f"{catalog['n_core_ingredients'].median():.0f}",
             f"- kcal/serving (reliable nutrition only): median {rel['kcal'].median():.0f} · protein median "
             f"{rel['protein_g'].median():.1f} g · ≥ 25 g protein: "
             f"{pct((rel['protein_g'] >= 25).sum(), len(rel))}", "",
             "| Allergen | Recipes containing it |", "|---|---:|"]
    for a in ALLERGENS:
        lines.append(f"| {a} | {pct(catalog['allergens'].map(lambda xs: a in xs).sum(), n)} |")
    lines += ["", "## Top categories", "", "| Category | Recipes |", "|---|---:|"]
    for cat, c in catalog["category"].value_counts().head(15).items():
        lines.append(f"| {cat} | {c:,} |")

    usage = Counter(i for ids in catalog["ingredient_ids"] for i in ids)
    lines += ["", "## Ingredients by number of catalog recipes",
              "Use this list to choose which ingredients get an Ecuador price first (step 3).", "",
              "| # | id | Spanish name | Group | Recipes | % of catalog |", "|---:|---|---|---|---:|---:|"]
    for k, (i, c) in enumerate(usage.most_common(), start=1):
        lines.append(f"| {k} | `{i}` | {ing[i].name_es} | {ing[i].group} | {c:,} | {pct(c, n)} |")
    unused = sorted(set(ing) - set(usage))
    if unused:
        lines += ["", f"Dictionary ids not used by any catalog recipe: {', '.join(unused)}"]

    lines += ["", "## Top 60 unrecognized ingredient names",
              "Each of these knocks recipes out of the catalog. Add a pattern to "
              "`data/reference/ingredients.csv` to bring them back.", "",
              "| Raw name | Mentions |", "|---|---:|"]
    for name, c in unmapped_counts.most_common(60):
        lines.append(f"| {name} | {c:,} |")

    REPORT.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"Catalog: {n:,} recipes, {len(usage)} ingredients used, mention coverage {mention_coverage:.1%}"
          f" ({time.time() - t0:.0f}s)")
    print(f"  -> data/processed/catalog.parquet, data/processed/recipe_ingredients.parquet, "
          f"{REPORT.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
