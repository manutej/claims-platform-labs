"""ICD-10-CM tables: counts, shape and known codes. Oracles come from FINDINGS.md and from
the CMS order files measured independently of the builder (see data/VERIFIED.md)."""
from __future__ import annotations

from collections import Counter

from conftest import DATA, read_tsv

HEADER = ["code", "code_dotted", "billable", "short_description"]

# Rows kept per year = every billable row + header rows of length 3, 4 and 6 (see data/LICENSES.md, size cut).
EXPECTED = {
    "fy2026": {"billable": 74_719, "headers": 16_032},
    "fy2027": {"billable": 74_879, "headers": 16_072},
}
# FINDINGS.md section 3: billable FY2026 codes by length.
FY26_BY_LENGTH = {3: 214, 4: 5_398, 5: 7_143, 6: 10_479, 7: 51_485}


def test_row_counts_per_year() -> None:
    for year, want in EXPECTED.items():
        header, rows = read_tsv(DATA / "icd10cm" / f"{year}.tsv")
        assert header == HEADER
        flags = Counter(r[2] for r in rows)
        assert flags["1"] == want["billable"], year
        assert flags["0"] == want["headers"], year
        assert len(rows) == want["billable"] + want["headers"], year


def test_fy2026_billable_counts_by_length_match_findings(icd26: dict[str, tuple[str, str, str]]) -> None:
    got = Counter(len(code) for code, (_, flag, _) in icd26.items() if flag == "1")
    assert dict(got) == FY26_BY_LENGTH


def test_row_shape_and_dot_rule(icd26: dict[str, tuple[str, str, str]], icd27: dict[str, tuple[str, str, str]]) -> None:
    for table in (icd26, icd27):
        for code, (dotted, flag, short) in table.items():
            assert "." not in code and code == code.upper() and 3 <= len(code) <= 7
            assert dotted == (code if len(code) == 3 else f"{code[:3]}.{code[3:]}")
            assert flag in ("0", "1")
            assert short.strip() == short and short != "" and len(short) <= 60


def test_codes_are_unique_within_a_year() -> None:
    for year in EXPECTED:
        _, rows = read_tsv(DATA / "icd10cm" / f"{year}.tsv")
        codes = [r[0] for r in rows]
        assert len(codes) == len(set(codes)), year


def test_known_codes_billable_versus_header(icd26: dict[str, tuple[str, str, str]], icd27: dict[str, tuple[str, str, str]]) -> None:
    for table in (icd26, icd27):
        assert table["S72001A"][:2] == ("S72.001A", "1")  # 7th character present: billable
        assert table["S72001"][:2] == ("S72.001", "0")  # header: needs a 7th character
        assert table["T360X1"][1] == "0"  # placeholder X in place, 7th char missing
        assert table["T360X1A"][1] == "1"
        assert "T3601A" not in table  # X stripped: not a code at all


def test_validity_depends_on_the_code_set_year(icd26: dict[str, tuple[str, str, str]], icd27: dict[str, tuple[str, str, str]]) -> None:
    assert icd26["D691"][1] == "1" and icd27["D691"][1] == "0"  # billable in FY26, header in FY27
    assert "C7831" not in icd26 and icd27["C7831"][1] == "1"  # new in FY27


def test_every_kept_header_has_a_billable_descendant(icd27: dict[str, tuple[str, str, str]]) -> None:
    billable = [c for c, (_, f, _) in icd27.items() if f == "1"]
    prefixes = {c[:n] for c in billable for n in range(3, len(c))}
    headers = [c for c, (_, f, _) in icd27.items() if f == "0"]
    assert headers and all(h in prefixes for h in headers)
