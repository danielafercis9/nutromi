"""Step 3 - Check the Ecuador price table and how much of the catalog it covers.

Run:
    .venv/Scripts/python scripts/03_price_report.py

Reads data/reference/price_observations.csv + portions.csv (see docs/pricing.md) and
data/processed/catalog.parquet. Writes reports/price_report.md.
"""

import sys
import time
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from nutromi.costs import PriceBook  # noqa: E402

REPORT = ROOT / "reports" / "price_report.md"


def main():
    book = PriceBook()
    ing = book.matcher.ingredients
    obs = pd.read_csv(ROOT / "data" / "reference" / "price_observations.csv")
    catalog = pd.read_parquet(ROOT / "data" / "processed" / "catalog.parquet",
                              columns=["recipe_id", "name", "meal_type", "servings", "ingredient_ids"])

    costs = [book.recipe_cost(ids, pantry=(), servings=s)
             for ids, s in zip(catalog["ingredient_ids"], catalog["servings"])]
    catalog["price_coverage"] = [c["price_coverage"] for c in costs]
    catalog["all_missing_cost"] = [c["missing_cost_usd"] for c in costs]
    catalog["cost_per_serving"] = [c["cost_per_serving_usd"] for c in costs]

    n = len(catalog)
    lines = ["# Ecuador price table", "", f"- Built: {time.strftime('%Y-%m-%d %H:%M')}",
             f"- Observations: {len(obs)} from {obs['store'].nunique()} stores "
             f"({', '.join(sorted(obs['store'].unique()))}), dated {obs['observed_at'].min()}"
             f"–{obs['observed_at'].max()}",
             f"- Ingredients with an observed price: {len(book.observed)} "
             f"(of {len(book.grams_per_serving)} prioritized)", ""]

    unpriced = [i for i in book.grams_per_serving if i not in book.observed]
    if unpriced:
        lines += [f"- Prioritized but not found in stores (use group estimate): {', '.join(unpriced)}", ""]

    lines += ["## Recipe coverage", "",
              f"- Recipes where every paid ingredient has an observed price: "
              f"{(catalog['price_coverage'] == 1).sum():,} ({100 * (catalog['price_coverage'] == 1).mean():.1f}%)",
              f"- Median price_coverage: {catalog['price_coverage'].median():.2f}",
              f"- Median cost per serving (recipes with servings): "
              f"${catalog['cost_per_serving'].median():.2f}",
              f"- Median cost of buying everything (smallest packages, empty pantry): "
              f"${catalog['all_missing_cost'].median():.2f}", "",
              "| Meal type | Recipes | Fully priced | Median cost/serving |", "|---|---:|---:|---:|"]
    for t, g in catalog.groupby("meal_type"):
        lines.append(f"| {t} | {len(g):,} | {100 * (g['price_coverage'] == 1).mean():.0f}% | "
                     f"${g['cost_per_serving'].median():.2f} |")

    lines += ["", "## Price per ingredient", "",
              "Average of stores. `package` = smallest package (what a missing ingredient costs).", "",
              "| # | id | Spanish name | $/kg | package $ | stores | portion g | $/portion |",
              "|---:|---|---|---:|---:|---:|---:|---:|"]
    for k, iid in enumerate(book.grams_per_serving, start=1):
        p = book.price(iid)
        stores = obs.loc[obs["ingredient_id"] == iid, "store"].nunique()
        portion = book.grams_per_serving[iid]
        if p.source == "observed":
            lines.append(f"| {k} | `{iid}` | {ing[iid].name_es} | {p.per_g_usd * 1000:.2f} | {p.package_usd:.2f} | "
                         f"{stores} | {portion:g} | {portion * p.per_g_usd:.3f} |")
        else:
            lines.append(f"| {k} | `{iid}` | {ing[iid].name_es} | ({p.source}) | | 0 | {portion:g} | |")

    lines += ["", "## Most expensive recipes per serving (check for mistakes)", "",
              "| Recipe | Type | $/serving | price coverage |", "|---|---|---:|---:|"]
    for _, r in catalog.nlargest(10, "cost_per_serving").iterrows():
        lines.append(f"| {r['name']} | {r['meal_type']} | {r['cost_per_serving']:.2f} | {r['price_coverage']:.2f} |")

    REPORT.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"{len(book.observed)} ingredients priced; {(catalog['price_coverage'] == 1).mean():.1%} of {n:,} "
          f"recipes fully priced -> {REPORT.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
