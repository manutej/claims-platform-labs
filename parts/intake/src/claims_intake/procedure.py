"""INT-3 (procedure code half): a code is accepted only if a table lists it and it is active on the DOS."""

from __future__ import annotations

import csv
from pathlib import Path

Windows = dict[str, list[tuple[str, str]]]  # code -> [(start, end)]; end "" means it never ends


def _read(path: Path, start_col: str, end_col: str, windows: Windows) -> None:
    with path.open(encoding="utf-8", newline="") as handle:
        lines = (line for line in handle if not line.startswith("#"))
        delimiter = "\t" if path.suffix == ".tsv" else ","
        for row in csv.DictReader(lines, delimiter=delimiter):
            windows.setdefault(row["code"], []).append((row[start_col], row[end_col]))


def load_table(reference: Path) -> Windows:
    """R-9: HCPCS uses `added` and `terminated` (not `effective`); the fictional table uses its own two columns."""
    windows: Windows = {}
    _read(reference / "hcpcs" / "hcpcs2027-jan.tsv", "added", "terminated", windows)
    _read(reference / "plan" / "procedures_fictional.csv", "effective_date", "termination_date", windows)
    return windows


def is_active(code: str, dos: str, table: Windows) -> bool:
    """INT-3: start <= DOS and (end is empty or DOS <= end); both ends inclusive. Dates are YYYY-MM-DD text."""
    return any(start <= dos and (end == "" or dos <= end) for start, end in table.get(code, []))
