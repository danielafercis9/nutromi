import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from nutromi.costs import PORTIONS_PATH, PriceBook  # noqa: E402
from nutromi.ingredients import IngredientMatcher  # noqa: E402

MATCHER = IngredientMatcher()

OBS = """ingredient_id,store,product,package_qty,package_unit,price_usd,url,observed_at
rice,A,Arroz 1kg,1000,g,1.20,u,2026-11-27
rice,A,Arroz 2kg,2000,g,2.00,u,2026-11-27
rice,B,Arroz 1kg,1000,g,1.40,u,2026-11-27
egg,A,Huevos x12,12,unit,2.40,u,2026-11-27
onion,A,Cebolla 1kg,1000,g,1.00,u,2026-11-27
tomato,A,Tomate 1kg,1000,g,3.00,u,2026-11-27
"""
PORTIONS = """priority,ingredient_id,grams_per_serving,grams_per_unit
1,rice,75,
2,egg,25,50
3,onion,50,150
4,tomato,60,120
"""


@pytest.fixture
def book(tmp_path):
    (tmp_path / "obs.csv").write_text(OBS, encoding="utf-8")
    (tmp_path / "por.csv").write_text(PORTIONS, encoding="utf-8")
    return PriceBook(MATCHER, tmp_path / "obs.csv", tmp_path / "por.csv")


def test_average_across_stores(book):
    p = book.price("rice")
    # smallest package per store: A 1.20, B 1.40 -> 1.30
    assert p.package_usd == pytest.approx(1.30)
    # per gram: A mean(0.0012, 0.0010)=0.0011, B 0.0014 -> 0.00125
    assert p.per_g_usd == pytest.approx(0.00125)
    assert p.source == "observed"


def test_unit_packages_use_grams_per_unit(book):
    assert book.price("egg").per_g_usd == pytest.approx(2.40 / (12 * 50))


def test_free_and_group_estimate(book):
    assert book.price("salt").source == "free"
    assert book.price("cumin").source == "free"            # herb/spice
    p = book.price("carrot")                               # vegetable, no price -> median of onion & tomato
    assert p.source == "group_estimate" and p.package_usd == pytest.approx(2.00)
    assert book.price("milk").source == "global_estimate"  # no dairy priced


def test_recipe_cost(book):
    r = book.recipe_cost(["rice", "egg", "onion", "salt", "carrot"], pantry=["rice"], servings=2)
    assert [m["id"] for m in r["missing_ingredients"]] == ["egg", "onion", "carrot"]
    assert r["missing_cost_usd"] == pytest.approx(2.40 + 1.00 + 2.00)
    assert r["price_coverage"] == 0.75                     # carrot estimated; salt is free
    assert r["cost_per_serving_usd"] is not None


def test_no_servings_means_no_cost_per_serving(book):
    assert book.recipe_cost(["rice"], servings=None)["cost_per_serving_usd"] is None
    assert book.recipe_cost(["rice"], servings=float("nan"))["cost_per_serving_usd"] is None
    import pandas as pd
    assert book.recipe_cost(["rice"], servings=pd.NA)["cost_per_serving_usd"] is None


def test_real_reference_files_load():
    book = PriceBook(MATCHER)
    assert len(book.grams_per_serving) == 80
    assert not any(book.is_free(i) for i in book.grams_per_serving)


def test_empty_prices_give_none(tmp_path):
    (tmp_path / "obs.csv").write_text(OBS.splitlines()[0] + "\n", encoding="utf-8")
    book = PriceBook(MATCHER, tmp_path / "obs.csv", PORTIONS_PATH)
    r = book.recipe_cost(["rice", "salt"], servings=2)
    assert r["missing_cost_usd"] is None and r["price_coverage"] == 0.0
