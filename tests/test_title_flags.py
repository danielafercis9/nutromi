import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from nutromi.title_flags import title_flags  # noqa: E402


@pytest.mark.parametrize("title,allergens,meat,animal", [
    ("Pan-Seared Rib Eye Steak With Smoked Paprika Rub", set(), True, True),
    ("Garlic Ginger Chicken Marinade!", set(), True, True),
    ("Shrimp Cocktail Sauce", {"shellfish"}, True, True),
    ("Grilled Salmon Rub", {"fish"}, True, True),
    ("Peanut Noodles", {"peanut"}, False, False),
    ("Deviled Eggs", {"egg"}, False, True),
    ("Eggplant Parmigiana", set(), False, False),
    ("Asparagus Soup", set(), False, False),
    ("Roast Potatoes With Lemon", set(), False, False),
    ("Cape Cod Molasses Cookies", set(), False, False),
    ("Better Than Red Lobster Cheddar Bay Biscuits", {"milk"}, False, True),
    ("Garlic Rubbed Roasted Cabbage Steaks", set(), False, False),
    ("Burger or Hot Dog Buns", set(), False, False),
    ("Vegetarian Chicken Nuggets", set(), False, False),
    ("Crab Apple Jelly", set(), False, False),
    ("Butternut Squash Soup", set(), False, False),
])
def test_title_flags(title, allergens, meat, animal):
    a, m, an = title_flags(title)
    assert (set(a), m, an) == (allergens, meat, animal)
