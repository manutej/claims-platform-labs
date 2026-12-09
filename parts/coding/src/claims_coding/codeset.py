"""COD-2 and COD-3: which ICD-10-CM release is in force, and is a code billable in it."""

from __future__ import annotations

import csv
import json
from dataclasses import dataclass
from functools import cache
from pathlib import Path


@cache
def _billable_codes(table: Path) -> frozenset[str]:
    """Read one release table (``code``, ``code_dotted``, ``billable``, ``short_description``, tab separated).

    Returns the codes whose ``billable`` flag is 1.
    """
    with table.open(encoding="utf-8", newline="") as handle:
        rows = csv.DictReader(handle, delimiter="\t")
        return frozenset(row["code"] for row in rows if row["billable"] == "1")


def is_billable(code: str, table: Path) -> bool:
    """COD-2: a code is valid only if the release table has it with billable = 1.

    A header (flag 0) and a code missing from the table are both not billable.
    COD-3, single-release form: validity follows the one table we are given.
    """
    return code in _billable_codes(table)


@dataclass(frozen=True)
class Release:
    """One row of releases.json: a release, the date it takes effect, and its table file."""

    id: str
    effective: str
    table: Path


@dataclass(frozen=True)
class CodeSetRegistry:
    """COD-3: the releases, in effective-date order. A release is rows in releases.json, not code."""

    releases: tuple[Release, ...]

    def release_for(self, dos: str) -> Release | None:
        """COD-3: the release in force on dos (until the next release's date), or None before the first."""
        in_force = [r for r in self.releases if r.effective <= dos]
        return in_force[-1] if in_force else None


def load_registry(reference: Path) -> CodeSetRegistry:
    """COD-3: read ``icd10cm/releases.json`` under the reference directory (files sit beside it)."""
    folder = reference / "icd10cm"
    rows = json.loads((folder / "releases.json").read_text(encoding="utf-8"))
    releases = (
        Release(row["id"], row["effective"], folder / row["file"]) for row in rows
    )
    return CodeSetRegistry(tuple(sorted(releases, key=lambda r: r.effective)))
