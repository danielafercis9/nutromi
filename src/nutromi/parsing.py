"""Helpers to read the Food.com (Kaggle irkaal) recipes.csv format.

The CSV was exported from R, so list columns look like:
    c("4", "1/4", NA, "1")
and durations use ISO 8601, like PT1H30M.
"""

import math
import re

_TOKEN = re.compile(r'"((?:[^"\\]|\\.)*)"|\bNA\b')
_DURATION = re.compile(r"^P(?:(\d+)D)?(?:T(?:(\d+)H)?(?:(\d+)M)?(?:(\d+)S)?)?$")
_FRACTION = re.compile(r"^\s*(\d+)?\s*(\d+)\s*/\s*(\d+)\s*$")


def _is_missing(value) -> bool:
    return value is None or (isinstance(value, float) and math.isnan(value))


def parse_r_vector(value) -> list:
    """c("a", NA, "b") -> ["a", None, "b"]. A single bare string becomes a one-item list."""
    if _is_missing(value):
        return []
    text = str(value).strip()
    if text in ("", "NA", "character(0)"):
        return []
    if not text.startswith("c("):
        return [text.strip('"')]
    items = []
    for match in _TOKEN.finditer(text[2:-1]):
        if match.group(0) == "NA":
            items.append(None)
        else:
            items.append(match.group(1).replace('\\"', '"'))
    return items


def parse_duration_minutes(value):
    """PT1H30M -> 90.0. Returns None if missing or unreadable."""
    if _is_missing(value):
        return None
    match = _DURATION.match(str(value).strip())
    if not match:
        return None
    days, hours, minutes, seconds = (int(g) if g else 0 for g in match.groups())
    return days * 1440 + hours * 60 + minutes + seconds / 60


def parse_quantity(text):
    """'1 1/2' -> 1.5, '1/4' -> 0.25, '3-4' -> 3.5, '2.5' -> 2.5. None if unreadable."""
    if text is None:
        return None
    text = str(text).strip()
    if not text:
        return None
    if "-" in text:
        parts = [parse_quantity(p) for p in text.split("-") if p.strip()]
        parts = [p for p in parts if p is not None]
        return sum(parts) / len(parts) if parts else None
    match = _FRACTION.match(text)
    if match:
        whole, num, den = match.groups()
        if int(den) == 0:
            return None
        return (int(whole) if whole else 0) + int(num) / int(den)
    try:
        return float(text)
    except ValueError:
        return None
