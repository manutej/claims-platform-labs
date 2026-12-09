"""HCPCS Level II (January 2027 release): counts, shape, and the no-CPT guarantee."""
from __future__ import annotations

import re

from conftest import DATA, read_tsv

HEADER = ["code", "short_description", "added", "effective", "terminated"]
LEVEL2 = re.compile(r"[A-CE-V][0-9]{4}")  # one letter plus four digits; D is the ADA's CDT series, excluded


def test_row_count_and_header() -> None:
    header, rows = read_tsv(DATA / "hcpcs" / "hcpcs2027-jan.tsv")
    assert header == HEADER
    assert len(rows) == 8_929  # procedure records in HCPC2027_JAN_ANWEB.txt, measured
    assert sum(1 for r in rows if r[4]) == 1_364  # terminated codes stay, with their end date


def test_no_cpt_and_no_cdt_content() -> None:
    _, rows = read_tsv(DATA / "hcpcs" / "hcpcs2027-jan.tsv")
    for code, short, *_ in rows:
        assert LEVEL2.fullmatch(code), code  # no five-digit CPT, no Category II/III (digit plus F/T/U), no D-series
        assert not re.search(r"\b\d{5}\b", short), code  # no CPT-shaped number in a descriptor ("cpt" as an abbreviation of "completed" is CMS text, not AMA content)
    assert len({r[0] for r in rows}) == len(rows)


def test_known_rows() -> None:
    _, rows = read_tsv(DATA / "hcpcs" / "hcpcs2027-jan.tsv")
    by_code = {r[0]: r for r in rows}
    assert by_code["G0008"] == ["G0008", "Admin influenza virus vac", "1994-01-01", "1996-01-01", ""]
    assert by_code["A4397"] == ["A4397", "Irrigation supply sleeve", "1990-01-01", "2022-01-01", "2021-12-31"]


def test_dates_and_description_limits() -> None:
    _, rows = read_tsv(DATA / "hcpcs" / "hcpcs2027-jan.tsv")
    iso = re.compile(r"\d{4}-\d{2}-\d{2}")
    for code, short, added, effective, terminated in rows:
        assert 0 < len(short) <= 28 and short == short.strip(), code
        assert iso.fullmatch(added) and iso.fullmatch(effective), code
        assert terminated == "" or iso.fullmatch(terminated), code
