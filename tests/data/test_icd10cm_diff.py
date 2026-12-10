"""FY2026 to FY2027 change table. FINDINGS.md: 190 added, 30 deleted (billable codes)."""
from __future__ import annotations

from collections import Counter

from conftest import DATA, read_tsv


def test_diff_counts_match_findings() -> None:
    header, rows = read_tsv(DATA / "icd10cm" / "fy2026-to-fy2027.tsv")
    assert header == ["change", "code", "old_text", "new_text"]
    counts = Counter(r[0] for r in rows)
    assert counts["added"] == 190
    assert counts["deleted"] == 30
    assert counts["revised"] == 4  # measured: 4 billable codes keep their code but change their text
    assert set(counts) == {"added", "deleted", "revised"}


def test_diff_agrees_with_the_year_tables(icd26: dict[str, tuple[str, str, str]], icd27: dict[str, tuple[str, str, str]]) -> None:
    _, rows = read_tsv(DATA / "icd10cm" / "fy2026-to-fy2027.tsv")
    bill26 = {c for c, v in icd26.items() if v[1] == "1"}
    bill27 = {c for c, v in icd27.items() if v[1] == "1"}
    assert {r[1] for r in rows if r[0] == "added"} == bill27 - bill26
    assert {r[1] for r in rows if r[0] == "deleted"} == bill26 - bill27
    for change, code, old, new in rows:
        if change == "added":
            assert old == "" and new == icd27[code][2]
        elif change == "deleted":
            assert old == icd26[code][2] and new == ""
        else:
            assert old != new and old and new


def test_known_diff_rows() -> None:
    _, rows = read_tsv(DATA / "icd10cm" / "fy2026-to-fy2027.tsv")
    by_code = {r[1]: r for r in rows}
    assert by_code["C7831"][0] == "added"
    assert by_code["D691"][0] == "deleted"
    assert by_code["Z2914"] == [
        "revised",
        "Z2914",
        "Encounter for prophylactic rabies immune globin",
        "Encounter for prophylactic rabies immune globulin",
    ]
