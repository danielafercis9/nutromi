"""The memory-saving rewrites must give exactly the same numbers as the straightforward versions."""

import sys
from pathlib import Path

import numpy as np
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
if not (ROOT / "data" / "processed" / "catalog.parquet").exists():
    pytest.skip("catalog not built", allow_module_level=True)

from nutromi.features import tfidf  # noqa: E402
from nutromi.recommender import Recommender  # noqa: E402


@pytest.fixture(scope="module")
def rec():
    return Recommender()


def test_vectorized_costs_match_pricebook(rec):
    rng = np.random.default_rng(0)
    for k in rng.choice(len(rec.df), 300, replace=False):
        expected = rec.prices.recipe_cost(rec.ids("ingredient_ids", k), servings=rec.df["servings"].iloc[k])
        assert rec.price_coverage[k] == pytest.approx(expected["price_coverage"])
        cps = rec.cost_per_serving[k]
        if expected["cost_per_serving_usd"] is None:
            assert np.isnan(cps)
        else:
            assert cps == pytest.approx(expected["cost_per_serving_usd"], abs=0.011)


def test_matrices_match_lists(rec):
    for k in (0, 100, 5000, len(rec.df) - 1):
        cols = set(rec.core_m[k].indices)
        assert cols == {rec.ing_index[i] for i in rec.ids("core_ingredient_ids", k)}


def test_tfidf_matches_scikit_learn(rec):
    sk = pytest.importorskip("sklearn")  # noqa: F841
    from sklearn.feature_extraction.text import TfidfTransformer
    from sklearn.preprocessing import normalize
    counts = rec.all_m[:2000].tocsr()
    expected = normalize(TfidfTransformer().fit_transform(counts))
    assert abs(tfidf(counts) - expected).max() < 1e-9
