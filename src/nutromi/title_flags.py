"""Safety net: flags read from the recipe title.

Food.com sometimes drops the main ingredient from the list ("Pan-Seared Rib Eye Steak With
Smoked Paprika Rub" lists only the rub), so a recipe can look vegan when it is not. Words in the
title that clearly name meat, seafood or an allergen are added to the recipe's flags.

The list is deliberately short and specific: generic dictionary patterns cause false hits on
titles ("soup" -> canned soup, "Cape Cod", "Red Lobster", "cabbage steaks").
"""

import re
from dataclasses import dataclass

MEAT_FREE_TITLE = re.compile(r"\b(?:vegan|vegetarian|veggie|meatless|mock|faux|tofu|seitan|tempeh)\b", re.I)


@dataclass(frozen=True)
class TitleRule:
    pattern: re.Pattern
    allergens: frozenset = frozenset()
    is_meat: bool = False
    is_animal: bool = False


def _rule(regex, allergens=(), meat=False, animal=False):
    return TitleRule(re.compile(regex, re.I), frozenset(allergens), meat, animal or meat)


TITLE_RULES = [
    _rule(r"\b(?:chicken|beef|pork|bacon|sausages?|lamb|veal|venison|duck|turkey|meatballs?|meatloaf|meat|"
          r"chorizo|prosciutto|pepperoni|salami|pastrami|brisket|jerky|carnitas|ribs?)\b", meat=True),
    _rule(r"\bham\b", meat=True),
    _rule(r"\bhamburgers?\b(?! buns?)|\bhot dogs?\b(?! buns?)", meat=True),
    _rule(r"^(?!.*\b(?:cabbage|cauliflower|portobello|mushroom|celeriac)\b).*\bsteaks?\b", meat=True),
    _rule(r"\b(?:fish|salmon|tuna|tilapia|halibut|trout|sardines?|anchov(?:y|ies)|mahi|swordfish|catfish|"
          r"snapper|haddock)\b|(?<!cape )\bcod\b", allergens=["fish"], meat=True),
    _rule(r"\b(?:shrimps?|prawns?|scallops|clams?|mussels?|oysters?|calamari|squid)\b|(?<!red )\blobsters?\b|"
          r"\bcrab(?!\s?apples?)s?\b", allergens=["shellfish"], meat=True),
    _rule(r"\bpeanuts?\b", allergens=["peanut"]),
    _rule(r"\b(?:almonds?|walnuts?|pecans?|cashews?|pistachios?|hazelnuts?|macadamias?)\b", allergens=["tree_nut"]),
    _rule(r"\b(?:sesame|tahini)\b", allergens=["sesame"]),
    _rule(r"\beggs?\b", allergens=["egg"], animal=True),
    _rule(r"\b(?:cheese|cheesy|parmesan|mozzarella|cheddar)\b", allergens=["milk"], animal=True),
]


def title_flags(title: str):
    """Return (allergens, is_meat, is_animal) implied by the recipe title."""
    if not title or MEAT_FREE_TITLE.search(title):
        return frozenset(), False, False
    allergens, meat, animal = set(), False, False
    for rule in TITLE_RULES:
        if rule.pattern.search(title):
            allergens |= rule.allergens
            meat |= rule.is_meat
            animal |= rule.is_animal
    return frozenset(allergens), meat, animal
