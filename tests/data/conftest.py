"""Shared paths for the reference-data tests. The tests read the vendored files only."""
from __future__ import annotations

import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
DATA = ROOT / "data"
sys.path.insert(0, str(DATA / "fetch"))


def read_tsv(path: Path) -> tuple[list[str], list[list[str]]]:
    """Return (header columns, data rows). Rows keep empty trailing cells."""
    lines = path.read_text(encoding="utf-8").split("\n")
    assert lines[-1] == "", f"{path.name} must end with a newline"
    header, *rows = [ln.split("\t") for ln in lines[:-1]]
    return header, rows


@pytest.fixture(scope="session")
def icd26() -> dict[str, tuple[str, str, str]]:
    _, rows = read_tsv(DATA / "icd10cm" / "fy2026.tsv")
    return {r[0]: (r[1], r[2], r[3]) for r in rows}


@pytest.fixture(scope="session")
def icd27() -> dict[str, tuple[str, str, str]]:
    _, rows = read_tsv(DATA / "icd10cm" / "fy2027.tsv")
    return {r[0]: (r[1], r[2], r[3]) for r in rows}
