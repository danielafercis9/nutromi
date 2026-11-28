"""Estimate what a recipe costs in Ecuador (decisions in docs/pricing.md).

- missing_cost_usd: smallest package of each missing ingredient (money paid at the store).
- cost_per_serving_usd: typical grams per serving x average price per gram (approximation).
- Free: salt/pepper/water (assumed_available) and every herb/spice.
- No observed price: median of the ingredient's group, else of all priced ingredients.
"""

import csv
from dataclasses import dataclass
from pathlib import Path
from statistics import mean, median

from nutromi.ingredients import IngredientMatcher

REFERENCE = Path(__file__).resolve().parents[2] / "data" / "reference"
OBSERVATIONS_PATH = REFERENCE / "price_observations.csv"
PORTIONS_PATH = REFERENCE / "portions.csv"


@dataclass(frozen=True)
class IngredientPrice:
    package_usd: float | None   # smallest package, averaged across stores
    per_g_usd: float | None
    source: str                 # observed | group_estimate | global_estimate | free | none


def _read_csv(path):
    with open(path, encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


class PriceBook:
    def __init__(self, matcher: IngredientMatcher | None = None,
                 observations_path: Path = OBSERVATIONS_PATH, portions_path: Path = PORTIONS_PATH):
        self.matcher = matcher or IngredientMatcher()
        ing = self.matcher.ingredients

        self.grams_per_serving: dict[str, float] = {}
        grams_per_unit: dict[str, float] = {}
        for row in _read_csv(portions_path):
            iid = row["ingredient_id"]
            if iid not in ing:
                raise ValueError(f"portions.csv: unknown ingredient '{iid}'")
            self.grams_per_serving[iid] = float(row["grams_per_serving"])
            if row.get("grams_per_unit"):
                grams_per_unit[iid] = float(row["grams_per_unit"])

        self.grams_per_unit = grams_per_unit
        # ingredient -> store -> list of (package_grams, price)
        by_store: dict[str, dict[str, list[tuple[float, float]]]] = {}
        for line_no, row in enumerate(_read_csv(observations_path), start=2):
            iid, unit = row["ingredient_id"], row["package_unit"]
            if iid not in ing:
                raise ValueError(f"price_observations.csv:{line_no} unknown ingredient '{iid}'")
            qty, price = float(row["package_qty"]), float(row["price_usd"])
            if unit in ("g", "ml"):
                grams = qty
            elif unit == "unit":
                if iid not in grams_per_unit:
                    raise ValueError(f"price_observations.csv:{line_no} '{iid}' sold per unit but "
                                     f"portions.csv has no grams_per_unit")
                grams = qty * grams_per_unit[iid]
            else:
                raise ValueError(f"price_observations.csv:{line_no} package_unit must be g, ml or unit")
            if grams <= 0 or price <= 0:
                raise ValueError(f"price_observations.csv:{line_no} quantity and price must be > 0")
            by_store.setdefault(iid, {}).setdefault(row["store"], []).append((grams, price))

        self.observed: dict[str, IngredientPrice] = {}
        for iid, stores in by_store.items():
            per_g = mean(mean(p / g for g, p in obs) for obs in stores.values())
            package = mean(min(obs)[1] for obs in stores.values())  # smallest package in each store
            self.observed[iid] = IngredientPrice(package, per_g, "observed")

        def medians(prices):
            prices = list(prices)
            if not prices:
                return None
            return IngredientPrice(median(p.package_usd for p in prices), median(p.per_g_usd for p in prices), "")

        self._global = medians(self.observed.values())
        groups = {ing[i].group for i in self.observed}
        self._group = {g: medians(p for i, p in self.observed.items() if ing[i].group == g) for g in groups}
        portions = list(self.grams_per_serving.values())
        self._global_portion = median(portions) if portions else None
        self._group_portion = {}
        for g in {ing[i].group for i in self.grams_per_serving}:
            self._group_portion[g] = median(v for i, v in self.grams_per_serving.items() if ing[i].group == g)

    def is_free(self, iid: str) -> bool:
        i = self.matcher[iid]
        return i.assumed_available or i.group == "herb_spice"

    def price(self, iid: str) -> IngredientPrice:
        if self.is_free(iid):
            return IngredientPrice(0.0, 0.0, "free")
        if iid in self.observed:
            return self.observed[iid]
        group = self._group.get(self.matcher[iid].group)
        if group:
            return IngredientPrice(group.package_usd, group.per_g_usd, "group_estimate")
        if self._global:
            return IngredientPrice(self._global.package_usd, self._global.per_g_usd, "global_estimate")
        return IngredientPrice(None, None, "none")

    def portion_g(self, iid: str) -> float | None:
        if iid in self.grams_per_serving:
            return self.grams_per_serving[iid]
        return self._group_portion.get(self.matcher[iid].group, self._global_portion)

    def recipe_cost(self, ingredient_ids, pantry=(), servings=None) -> dict:
        pantry = set(pantry)
        paid = [i for i in dict.fromkeys(ingredient_ids) if not self.is_free(i)]
        prices = {i: self.price(i) for i in paid}

        missing = [{"id": i, "estimated_cost_usd": prices[i].package_usd, "price_source": prices[i].source}
                   for i in paid if i not in pantry]
        if any(m["estimated_cost_usd"] is None for m in missing):
            missing_cost = None
        else:
            missing_cost = round(sum(m["estimated_cost_usd"] for m in missing), 2)

        try:  # None, NaN and pandas <NA> all mean "no servings count"
            has_servings = bool(servings > 0)
        except TypeError:
            has_servings = False
        per_serving = None
        if has_servings and all(prices[i].per_g_usd is not None for i in paid):
            per_serving = round(sum(self.portion_g(i) * prices[i].per_g_usd for i in paid), 2)

        observed = sum(prices[i].source == "observed" for i in paid)
        return {
            "missing_ingredients": missing,
            "missing_cost_usd": missing_cost,
            "cost_per_serving_usd": per_serving,
            "price_coverage": round(observed / len(paid), 2) if paid else 1.0,
        }
