"""COD-5: age edits use completed years on the date of service."""

from __future__ import annotations

import csv
from datetime import date
from functools import cache
from pathlib import Path

# COD-5: inclusive age ranges of the four lists in age_edits.tsv.
RANGES = {
    "newborn": (0, 0),
    "pediatric": (0, 17),
    "maternity": (9, 64),
    "adult": (15, 124),
}


def age_on(dob: str, dos: str) -> int:
    """COD-5: birthdays reached on or before dos. A 29 February birthday counts on 1 March in a common year."""
    born, served = date.fromisoformat(dob), date.fromisoformat(dos)
    before_birthday = (served.month, served.day) < (born.month, born.day)
    return served.year - born.year - before_birthday


@cache
def _lists_for(edits: Path) -> dict[str, frozenset[str]]:
    """Read age_edits.tsv (``list``, ``code``): the codes of each age list."""
    lists: dict[str, set[str]] = {name: set() for name in RANGES}
    with edits.open(encoding="utf-8", newline="") as handle:
        for row in csv.DictReader(handle, delimiter="\t"):
            lists[row["list"]].add(row["code"])
    return {name: frozenset(codes) for name, codes in lists.items()}


def age_law(code: str, dob: str, dos: str, edits: Path) -> str | None:
    """COD-5: ``COD-5`` when the code is in an age list and the age is outside that list's range."""
    age = age_on(dob, dos)
    for name, codes in _lists_for(edits).items():
        low, high = RANGES[name]
        if code in codes and not low <= age <= high:
            return "COD-5"
    return None
