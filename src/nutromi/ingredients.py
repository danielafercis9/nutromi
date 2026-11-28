"""Map raw Food.com ingredient names to Nutromi canonical ingredients.

The dictionary lives in data/reference/ingredients.csv. Each row has a regex
`pattern`; rows are tried top to bottom and the first match wins, so specific
names ("peanut butter") must sit above general ones ("butter"). The same id can
appear on several rows (with identical metadata) to place extra patterns
at a different priority.
"""

import csv
import re
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path

DEFAULT_PATH = Path(__file__).resolve().parents[2] / "data" / "reference" / "ingredients.csv"

ALLERGENS = ("milk", "egg", "peanut", "tree_nut", "wheat", "soy", "fish", "shellfish", "sesame")


@dataclass(frozen=True)
class Ingredient:
    id: str
    name_en: str
    name_es: str
    group: str
    allergens: frozenset
    is_meat: bool
    is_animal: bool
    assumed_available: bool


def normalize_name(name: str) -> str:
    """Lowercase, drop text in parentheses and leading filler words."""
    s = str(name).lower().strip()
    s = re.sub(r"\(.*?\)", " ", s)
    # labels that mention salt/sugar but don't mean "add salt/sugar"
    s = re.sub(r"\b(no[- ]salt[- ]added|salt[- ]free|low[- ]salt|reduced[- ]salt|sugar[- ]free|no[- ]sugar[- ]added)\b",
               " ", s)
    s = re.sub(r"^(of|a|an|some)\s+", "", s)
    s = re.sub(r"\s+", " ", s)
    return s.strip(" ,.-*")


class IngredientMatcher:
    def __init__(self, path: Path = DEFAULT_PATH):
        self.path = Path(path)
        self.ingredients: dict[str, Ingredient] = {}
        self._rules: list[tuple[re.Pattern, str]] = []
        with open(self.path, encoding="utf-8", newline="") as f:
            for line_no, row in enumerate(csv.DictReader(f), start=2):
                allergens = frozenset(a for a in row["allergens"].split(";") if a)
                unknown = allergens - set(ALLERGENS)
                if unknown:
                    raise ValueError(f"{self.path.name}:{line_no} unknown allergen(s) {unknown}")
                ing = Ingredient(
                    id=row["id"], name_en=row["name_en"], name_es=row["name_es"], group=row["group"],
                    allergens=allergens, is_meat=row["is_meat"] == "1", is_animal=row["is_animal"] == "1",
                    assumed_available=row["assumed_available"] == "1",
                )
                previous = self.ingredients.get(ing.id)
                if previous is not None and previous != ing:
                    raise ValueError(f"{self.path.name}:{line_no} id '{ing.id}' repeated with different metadata")
                self.ingredients.setdefault(ing.id, ing)
                try:
                    self._rules.append((re.compile(row["pattern"]), ing.id))
                except re.error as e:
                    raise ValueError(f"{self.path.name}:{line_no} bad pattern for '{ing.id}': {e}") from e
        self.match = lru_cache(maxsize=None)(self._match)

    def _match(self, raw_name: str):
        """Return the canonical id for a raw ingredient name, or None if no rule matches."""
        name = normalize_name(raw_name)
        if not name:
            return None
        for pattern, ing_id in self._rules:
            if pattern.search(name):
                return ing_id
        return None

    def __getitem__(self, ing_id: str) -> Ingredient:
        return self.ingredients[ing_id]
