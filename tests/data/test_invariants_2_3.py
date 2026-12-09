"""RED tests for the invariants in spec/DATA.md section 2.3 (build-plan cell 1.2b).

Each test cites the spec/DATA.md line it implements. Every test first asserts that its file exists, so a missing
artifact fails as an assertion with its DATA.md line in the message, never as an import or collection error.

ASK items (see tests/data/RED-RUN-1.2b-1.4.md) are not asserted here:
- DATA.md:85 gives "about 3,480" rows for age_edits.tsv; no tolerance is stated, so no row count is asserted.
- DATA.md:86 gives "about 50" rows for pos.tsv; no tolerance is stated, so no row count is asserted.
- DATA.md:84 does not say where the April 2026 equality evidence lives in a clean clone (the download cache is
  git-ignored). The test reads the pinned source from data/SOURCES.json and needs the cached zip; see the ASK record.
"""

from __future__ import annotations

import json
import re

import fetch_cms
from conftest import DATA, read_tsv

ICD = DATA / "icd10cm"
RELEASES_PATH = ICD / "releases.json"
AGE_EDITS_PATH = DATA / "mce" / "age_edits.tsv"
POS_PATH = DATA / "pos" / "pos.tsv"

# DATA.md:83 (verbatim rows)
RELEASES = [
    {"id": "icd10cm-fy2026", "effective": "2025-10-01", "file": "fy2026.tsv"},
    {"id": "icd10cm-fy2027", "effective": "2026-10-01", "file": "fy2027.tsv"},
]

# DATA.md:84 (check-only file, not vendored)
APRIL_2026_URL = "https://www.cms.gov/files/zip/april-1-2026-code-descriptions-tabular-order.zip"
APRIL_2026_SHA256 = "4fd9d8b37f02ab42827c7e7be30595c005b0cc3a6bae7a515e3f4c86b6918688"
APRIL_2026_BYTES = 2_242_530

# DATA.md:85
AGE_LISTS = {"newborn", "pediatric", "maternity", "adult"}
AGE_LIST_CASES = [("newborn", "Z3800"), ("pediatric", "Z00129"), ("maternity", "O0900"), ("adult", "F0390")]

# DATA.md:86
POS_REQUIRED = {"02", "10", "11", "12", "19", "21", "22", "23"}

# DATA.md:88
NEW_FILES_BYTE_LIMIT = 200_000  # "under 0.2 MB"


def test_releases_json_lists_the_two_releases_in_order() -> None:
    """DATA.md:83: releases.json holds exactly the FY2026 and FY2027 rows, in that order."""
    assert RELEASES_PATH.is_file(), "DATA.md:83: data/icd10cm/releases.json does not exist yet"
    assert json.loads(RELEASES_PATH.read_text(encoding="utf-8")) == RELEASES


def test_a_third_release_row_needs_only_data() -> None:
    """DATA.md:83: releases are data, so a third row must need no code change.

    Proxy check only: every row has exactly the keys id, effective, file; effective is an ISO date; rows are in
    effective-date order; each named file is vendored. Whether a loader needs no change is not testable until a
    loader exists (ASK in the RED record).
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


def test_april_2026_billable_set_equals_october_2025() -> None:
    """DATA.md:84: the April 2026 order file has the same billable set as the October 2025 (FY2026) file.

    The April file is check-only. Its pin must be in data/SOURCES.json, and its cached zip must be present for the
    comparison (ASK: where this evidence lives in a clean clone).
    """
    sources = json.loads((DATA / "SOURCES.json").read_text(encoding="utf-8"))["sources"]
    pins = [s for s in sources if s["url"] == APRIL_2026_URL]
    assert len(pins) == 1, "DATA.md:84: the April 2026 check file is not pinned in data/SOURCES.json"
    pin = pins[0]
    assert pin["sha256"] == APRIL_2026_SHA256, "DATA.md:84: pinned April 2026 sha256 differs from the measured one"
    assert pin["bytes"] == APRIL_2026_BYTES, "DATA.md:84: pinned April 2026 byte count differs from the measured one"

    zipped = fetch_cms.DEFAULT_CACHE / f"{pin['name']}.zip"
    assert zipped.is_file(), f"DATA.md:84: cached April 2026 zip {zipped.name} is not present for the comparison"
    april = {row.code for row in fetch_cms.icd_rows_from_zip(zipped.read_bytes(), 2026) if row.billable}

    _, rows = read_tsv(ICD / "fy2026.tsv")
    october = {r[0] for r in rows if r[2] == "1"}
    assert april == october, (
        f"DATA.md:84: billable sets differ: {len(april - october)} added, {len(october - april)} removed"
    )


def test_age_edits_has_the_four_lists_with_the_named_codes() -> None:
    """DATA.md:85: age_edits.tsv has columns list, code; four lists; the four named codes sit in their lists."""
    assert AGE_EDITS_PATH.is_file(), "DATA.md:85: data/mce/age_edits.tsv does not exist yet"
    header, rows = read_tsv(AGE_EDITS_PATH)
    assert header == ["list", "code"]
    assert {r[0] for r in rows} == AGE_LISTS
    listed = {(r[0], r[1]) for r in rows}
    for list_name, code in AGE_LIST_CASES:
        assert (list_name, code) in listed, f"DATA.md:85: {code} is not in the {list_name} list"


def test_every_age_edit_code_exists_in_fy2026_or_fy2027(
    icd26: dict[str, tuple[str, str, str]], icd27: dict[str, tuple[str, str, str]]
) -> None:
    """DATA.md:85: every code in age_edits.tsv exists in the FY2026 or FY2027 table (code without a dot)."""
    assert AGE_EDITS_PATH.is_file(), "DATA.md:85: data/mce/age_edits.tsv does not exist yet"
    _, rows = read_tsv(AGE_EDITS_PATH)
    known = set(icd26) | set(icd27)
    missing = sorted({r[1] for r in rows} - known)
    assert not missing, f"DATA.md:85: age-edit codes absent from both releases: {missing[:10]}"


def test_pos_table_lists_the_required_place_of_service_codes() -> None:
    """DATA.md:86: pos.tsv has columns code, name and contains 02, 10, 11, 12, 19, 21, 22, 23."""
    assert POS_PATH.is_file(), "DATA.md:86: data/pos/pos.tsv does not exist yet"
    header, rows = read_tsv(POS_PATH)
    assert header == ["code", "name"]
    codes = {r[0] for r in rows}
    assert POS_REQUIRED <= codes, f"DATA.md:86: missing place-of-service codes {sorted(POS_REQUIRED - codes)}"


def test_new_files_add_under_point_two_megabytes() -> None:
    """DATA.md:88: the four new files together add under 0.2 MB to the vendored data."""
    new_files = [RELEASES_PATH, AGE_EDITS_PATH, POS_PATH]
    for path in new_files:
        assert path.is_file(), f"DATA.md:88: {path.relative_to(DATA)} does not exist yet"
    total = sum(p.stat().st_size for p in new_files)
    assert total < NEW_FILES_BYTE_LIMIT, f"DATA.md:88: new files add {total} bytes, limit is {NEW_FILES_BYTE_LIMIT}"
