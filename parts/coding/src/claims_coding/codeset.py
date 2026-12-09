"""COD-2 and COD-3 (single-release form): is a code billable in the ICD-10-CM table we ship."""

from __future__ import annotations

import csv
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
