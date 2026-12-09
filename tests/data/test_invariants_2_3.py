"""RED tests for the invariants in spec/DATA.md section 2.3 (build-plan cell 1.2b), with the section 7 rulings.

Each test cites the spec/DATA.md line it implements; rulings are cited as DATA.md §7.N. Every test first asserts that
its file exists (or that its pin exists), so a missing artifact fails as an assertion, never as an import error.
"""

from __future__ import annotations

import hashlib
import json
import re
from collections import Counter

import pytest

import fetch_cms
from conftest import DATA, read_tsv

ICD = DATA / "icd10cm"
RELEASES_PATH = ICD / "releases.json"
AGE_EDITS_PATH = DATA / "mce" / "age_edits.tsv"
POS_PATH = DATA / "pos" / "pos.tsv"
SOURCES_PATH = DATA / "SOURCES.json"

# DATA.md:83 (verbatim rows)
RELEASES = [
    {"id": "icd10cm-fy2026", "effective": "2025-10-01", "file": "fy2026.tsv"},
    {"id": "icd10cm-fy2027", "effective": "2026-10-01", "file": "fy2027.tsv"},
]

# DATA.md:84 and §7.4: the check-only April 2026 file, pinned under this name
APRIL_2026_URL = "https://www.cms.gov/files/zip/april-1-2026-code-descriptions-tabular-order.zip"
APRIL_2026_NAME = "icd10cm-2026-april"
APRIL_2026_SHA256 = "4fd9d8b37f02ab42827c7e7be30595c005b0cc3a6bae7a515e3f4c86b6918688"
APRIL_2026_BYTES = 2_242_530
APRIL_2026_BILLABLE_COUNT = 74_719  # §7.4(a): billable_count

# DATA.md:85 and §7.6
AGE_LISTS = {"newborn", "pediatric", "maternity", "adult"}
AGE_LIST_CASES = [("newborn", "Z3800"), ("pediatric", "Z00129"), ("maternity", "O0900"), ("adult", "F0390")]
AGE_LIST_COUNTS = {"newborn": 42, "pediatric": 125, "maternity": 2_543, "adult": 856}  # §7.6, row 5
AGE_ROWS_TOTAL = 3_566

# DATA.md:86 and §7.6
POS_REQUIRED = {"02", "10", "11", "12", "19", "21", "22", "23"}
POS_ROWS = 52  # §7.6, row 6: 52 assigned codes
POS_ABSENT = {"59", "98"}  # §7.6, row 6

# DATA.md:88 and §7.10
NEW_FILES_BYTE_LIMIT = 200_000


def billable_digest(codes: set[str]) -> str:
    """DATA.md §7.4(a): SHA-256 over the billable codes (no dot), sorted ascending, each followed by a line feed."""
    return hashlib.sha256("".join(f"{c}\n" for c in sorted(codes)).encode("utf-8")).hexdigest()


def fy2026_billable() -> set[str]:
    _, rows = read_tsv(ICD / "fy2026.tsv")
    return {r[0] for r in rows if r[2] == "1"}


def test_releases_json_lists_the_two_releases_in_order() -> None:
    """DATA.md:83: releases.json holds exactly the FY2026 and FY2027 rows, in that order."""
    assert RELEASES_PATH.is_file(), "DATA.md:83: data/icd10cm/releases.json does not exist yet"
    assert json.loads(RELEASES_PATH.read_text(encoding="utf-8")) == RELEASES


def test_a_third_release_row_needs_only_data() -> None:
    """DATA.md:83 and §7.5: shape proxy only. Every row has exactly id, effective, file; effective is an ISO date;
    rows are in effective-date order; each named file is vendored. The loader property is the coding lane's (§7.5).
    """
    assert RELEASES_PATH.is_file(), "DATA.md:83: data/icd10cm/releases.json does not exist yet"
    rows = json.loads(RELEASES_PATH.read_text(encoding="utf-8"))
    assert isinstance(rows, list) and rows, "DATA.md:83: releases.json must be a non-empty list"
    for row in rows:
        assert isinstance(row, dict) and set(row) == {"id", "effective", "file"}, f"DATA.md:83: bad row {row!r}"
        assert re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}", row["effective"]), row
        assert (ICD / row["file"]).is_file(), f"DATA.md:83: {row['file']} is not vendored"
    effectives = [row["effective"] for row in rows]
    assert effectives == sorted(effectives), "DATA.md:83: releases must be in effective-date order"


def _april_pin() -> dict[str, object]:
    """The pin in data/SOURCES.json for the April file, by URL (DATA.md:84, §7.4(a))."""
    sources = json.loads(SOURCES_PATH.read_text(encoding="utf-8"))["sources"]
    pins = [s for s in sources if s["url"] == APRIL_2026_URL]
    assert len(pins) == 1, "DATA.md:84: the April 2026 check file is not pinned in data/SOURCES.json"
    pin: dict[str, object] = pins[0]
    assert pin["name"] == APRIL_2026_NAME, "DATA.md:84 and §7.4(a): April pin must be named icd10cm-2026-april"
    assert pin["check_only"] is True, "DATA.md:84 and §7.4(a): April pin must say check_only: true"
    assert pin["sha256"] == APRIL_2026_SHA256, "DATA.md:84: pinned April 2026 sha256 differs from the measured one"
    assert pin["bytes"] == APRIL_2026_BYTES, "DATA.md:84: pinned April 2026 byte count differs from the measured one"
    retrieved = pin.get("retrieved")
    assert isinstance(retrieved, str) and re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}", retrieved), (
        "DATA.md:84 and §7.4(a): April pin needs a retrieved date"
    )
    return pin


def test_april_2026_billable_set_equals_october_2025() -> None:
    """DATA.md:84 and §7.4(b): maintainer-only zip comparison. Pins first, then skip without the download cache.

    The comparison needs data/fetch/.cache/ (git-ignored). In a clean clone it is skipped with the §7.4 reason.
    """
    pin = _april_pin()
    zipped = fetch_cms.DEFAULT_CACHE / f"{pin['name']}.zip"
    if not zipped.is_file():
        pytest.skip("no download cache; run `python data/fetch/fetch_cms.py fetch` to enable this check")
    april = {row.code for row in fetch_cms.icd_rows_from_zip(zipped.read_bytes(), 2026) if row.billable}
    october = fy2026_billable()
    assert april == october, (
        f"DATA.md:84: billable sets differ: {len(april - october)} added, {len(october - april)} removed"
    )
    assert billable_digest(april) == pin.get("billable_sha256"), "DATA.md:84 and §7.4(b): recorded digest differs from the zip"


def test_april_2026_recorded_billable_digest_equals_october_2025() -> None:
    """DATA.md:84 and §7.4(a): clean-clone check. The pinned digest and count equal those of fy2026.tsv. Never skips."""
    pin = _april_pin()
    october = fy2026_billable()
    assert len(october) == APRIL_2026_BILLABLE_COUNT, "DATA.md:84: fy2026.tsv does not hold 74,719 billable codes"
    assert pin.get("billable_count") == APRIL_2026_BILLABLE_COUNT, "DATA.md:84 and §7.4(a): recorded billable_count"
    assert pin.get("billable_sha256") == billable_digest(october), (
        "DATA.md:84 and §7.4(a): recorded billable_sha256 differs from the digest of fy2026.tsv billable codes"
    )


def test_age_edits_has_the_four_lists_with_the_named_codes() -> None:
    """DATA.md:85 and §7.6: columns list, code; four lists; the four named codes in their lists; counts per list."""
    assert AGE_EDITS_PATH.is_file(), "DATA.md:85: data/mce/age_edits.tsv does not exist yet"
    header, rows = read_tsv(AGE_EDITS_PATH)
    assert header == ["list", "code"]
    assert {r[0] for r in rows} == AGE_LISTS
    listed = {(r[0], r[1]) for r in rows}
    for list_name, code in AGE_LIST_CASES:
        assert (list_name, code) in listed, f"DATA.md:85: {code} is not in the {list_name} list"
    counts = Counter(r[0] for r in rows)
    for list_name, n in AGE_LIST_COUNTS.items():
        assert counts[list_name] == n, f"DATA.md:85 and §7.6: {list_name} has {counts[list_name]} rows, expected {n}"
    assert len(rows) == AGE_ROWS_TOTAL, f"DATA.md:85 and §7.6: {len(rows)} rows, expected {AGE_ROWS_TOTAL}"
    assert len(listed) == len(rows), "DATA.md:85 and §7.6: a (list, code) pair is repeated"


def test_every_age_edit_code_exists_in_fy2026_or_fy2027(
    icd26: dict[str, tuple[str, str, str]], icd27: dict[str, tuple[str, str, str]]
) -> None:
    """DATA.md:85: every code in age_edits.tsv exists in the FY2026 or FY2027 table (code without a dot, §7.10)."""
    assert AGE_EDITS_PATH.is_file(), "DATA.md:85: data/mce/age_edits.tsv does not exist yet"
    _, rows = read_tsv(AGE_EDITS_PATH)
    known = set(icd26) | set(icd27)
    missing = sorted({r[1] for r in rows} - known)
    assert not missing, f"DATA.md:85: age-edit codes absent from both releases: {missing[:10]}"


def test_pos_table_lists_the_required_place_of_service_codes() -> None:
    """DATA.md:86 and §7.6: columns code, name; 52 rows with unique two-digit codes; 02, 10, 11, 12, 19, 21, 22, 23
    present; 59 and 98 absent."""
    assert POS_PATH.is_file(), "DATA.md:86: data/pos/pos.tsv does not exist yet"
    header, rows = read_tsv(POS_PATH)
    assert header == ["code", "name"]
    codes = [r[0] for r in rows]
    assert len(rows) == POS_ROWS, f"DATA.md:86 and §7.6: {len(rows)} rows, expected {POS_ROWS}"
    assert all(re.fullmatch(r"[0-9]{2}", c) for c in codes), "DATA.md:86 and §7.6: codes must be two digits"
    assert len(set(codes)) == len(codes), "DATA.md:86 and §7.6: codes must be unique"
    assert POS_REQUIRED <= set(codes), f"DATA.md:86: missing place-of-service codes {sorted(POS_REQUIRED - set(codes))}"
    assert not (POS_ABSENT & set(codes)), f"DATA.md:86 and §7.6: codes that must be absent are present: {sorted(POS_ABSENT & set(codes))}"


def test_new_files_add_under_point_two_megabytes() -> None:
    """DATA.md:88 and §7.10: the three new files together (releases.json, age_edits.tsv, pos.tsv) add under 200,000 bytes."""
    new_files = [RELEASES_PATH, AGE_EDITS_PATH, POS_PATH]
    for path in new_files:
        assert path.is_file(), f"DATA.md:88: {path.relative_to(DATA)} does not exist yet"
    total = sum(p.stat().st_size for p in new_files)
    assert total < NEW_FILES_BYTE_LIMIT, f"DATA.md:88: new files add {total} bytes, limit is {NEW_FILES_BYTE_LIMIT}"
