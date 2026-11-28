import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from nutromi.meal_type import meal_type  # noqa: E402


@pytest.mark.parametrize("category,keywords,expected", [
    ("Cheesecake", ["Easy"], "dessert"),
    ("Smoothies", [], "drink"),
    ("Salad Dressings", [], "sauce"),
    ("Yeast Breads", ["Oven"], "bread"),
    ("Breakfast", ["Easy"], "breakfast"),
    ("Lunch/Snacks", [], "snack"),
    ("Apple", ["Fruit", "Dessert"], "dessert"),
    ("Fruit", ["Beverages"], "drink"),
    ("Chicken Breast", ["Easy", "< 30 Mins"], "main"),
    ("Vegetable", None, "main"),
    (None, [], "main"),
])
def test_meal_type(category, keywords, expected):
    assert meal_type(category, keywords) == expected
