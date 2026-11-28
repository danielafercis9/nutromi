"""API + baseline recommender tests. Need data/processed/catalog.parquet (run scripts 01 and 02)."""

import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
if not (ROOT / "data" / "processed" / "catalog.parquet").exists():
    pytest.skip("catalog not built", allow_module_level=True)

from fastapi.testclient import TestClient  # noqa: E402

import nutromi.api as api  # noqa: E402


@pytest.fixture(scope="module")
def client(tmp_path_factory):
    api.INTERACTIONS_PATH = tmp_path_factory.mktemp("interactions") / "interactions.jsonl"
    with TestClient(api.app) as c:
        yield c


STUDENT = {"pantry": ["rice", "egg", "onion", "tomato", "tuna"], "max_budget_usd": 3, "max_time_min": 30,
           "goal": "high_protein", "restrictions": ["peanut"], "limit": 5, "model": "baseline"}


def test_health(client):
    assert client.get("/health").json()["status"] == "ok"


def test_ingredient_search_ignores_accents(client):
    items = client.get("/ingredients", params={"q": "limon"}).json()["items"]
    assert "lemon" in [i["id"] for i in items]
    ids = [i["id"] for i in client.get("/ingredients", params={"q": "pollo"}).json()["items"]]
    assert "chicken_breast" in ids and "cabbage" not in ids  # "re-pollo"


def test_recommendations_respect_hard_filters(client):
    body = client.post("/recommendations", json=STUDENT).json()
    assert body["model_version"] == "baseline_v0" and body["results"]
    rec = api.STATE["rec"]
    for r in body["results"]:
        row = rec.df.iloc[rec.by_id[r["recipe_id"]]]
        assert r["total_time_min"] <= 30
        assert r["missing_cost_usd"] <= 3
        assert "peanut" not in rec.ids("allergens", rec.by_id[r["recipe_id"]])
        assert row["meal_type"] != "sauce"
        assert r["have_ingredients"] and row["n_core_ingredients"] >= 2
        assert set(r["why"]) == {"es", "en"}
    assert [r["rank"] for r in body["results"]] == list(range(1, len(body["results"]) + 1))


def test_vegan_filter_uses_title_safety_net(client):
    body = client.post("/recommendations", json={"pantry": ["olive_oil", "garlic", "pasta", "tomato"],
                                                 "diet": "vegan", "limit": 20}).json()
    names = " ".join(r["name"].lower() for r in body["results"])
    assert "steak" not in names and "chicken" not in names
    rec = api.STATE["rec"]
    assert all(rec.df.iloc[rec.by_id[r["recipe_id"]]]["is_vegan"] for r in body["results"])


def test_meal_type_filter(client):
    body = client.post("/recommendations", json={"pantry": ["flour", "sugar", "egg", "butter"],
                                                 "meal_type": ["dessert"]}).json()
    assert body["results"] and all(r["meal_type"] == "dessert" for r in body["results"])


def test_ingredient_restriction(client):
    body = client.post("/recommendations", json={"pantry": ["rice", "egg", "onion"], "restrictions": ["onion"],
                                                 "limit": 20}).json()
    assert all("onion" not in r["have_ingredients"] for r in body["results"])


def test_impossible_request_returns_empty_list(client):
    body = client.post("/recommendations", json={"pantry": ["rice"], "max_time_min": 1, "max_budget_usd": 0}).json()
    assert body["results"] == []


@pytest.mark.parametrize("bad", [{"pantry": ["unicorn"]}, {"pantry": ["rice"], "goal": "bulk"},
                                 {"pantry": ["rice"], "restrictions": ["gluten-ish"]}, {"pantry": []},
                                 {"pantry": ["rice"], "limit": 50}])
def test_invalid_requests_are_422(client, bad):
    assert client.post("/recommendations", json=bad).status_code == 422


def ltr_available():
    return api.STATE["rec"].ltr is not None


@pytest.mark.parametrize("liked", [False, True])
def test_ltr_respects_the_same_hard_filters(client, liked):
    if not ltr_available():
        pytest.skip("ltr model not trained")
    body = dict(STUDENT, model="ltr", limit=10)
    if liked:
        rec = api.STATE["rec"]
        body["liked_recipe_ids"] = [int(x) for x in rec.df["recipe_id"].iloc[:5]]
    out = client.post("/recommendations", json=body).json()
    assert out["model_version"].startswith("ltr") and out["results"]
    rec = api.STATE["rec"]
    for r in out["results"]:
        row = rec.df.iloc[rec.by_id[r["recipe_id"]]]
        assert r["total_time_min"] <= 30 and r["missing_cost_usd"] <= 3
        assert "peanut" not in rec.ids("allergens", rec.by_id[r["recipe_id"]]) and row["meal_type"] != "sauce"
        assert r["have_ingredients"] and row["n_core_ingredients"] >= 2


def test_default_model_and_unknown_liked(client):
    out = client.post("/recommendations", json=dict(STUDENT, model=None)).json()
    assert out["model_version"] == ("ltr_v1" if ltr_available() else "baseline_v0")
    bad = client.post("/recommendations", json=dict(STUDENT, liked_recipe_ids=[-1]))
    assert bad.status_code == 422


def test_recipe_detail(client):
    rid = client.post("/recommendations", json=STUDENT).json()["results"][0]["recipe_id"]
    r = client.get(f"/recipes/{rid}", params={"pantry": "rice,egg"}).json()
    assert r["recipe_id"] == rid and r["ingredients"] and r["instructions"]
    assert all("in_pantry" in i for i in r["ingredients"])
    assert client.get("/recipes/999999999").status_code == 404


def test_interactions(client):
    rid = client.post("/recommendations", json=STUDENT).json()["results"][0]["recipe_id"]
    assert client.post("/interactions", json={"recipe_id": rid, "event": "cooked", "rating": 5}).status_code == 201
    assert client.post("/interactions", json={"recipe_id": rid, "event": "opened", "rating": 5}).status_code == 422
    assert api.INTERACTIONS_PATH.read_text(encoding="utf-8").count("\n") == 1
