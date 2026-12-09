"""Provenance, licence text, checksum stability and size budget of the vendored data."""
from __future__ import annotations

import hashlib
import io
import json
import os
import zipfile
from pathlib import Path

import pytest

import fetch_cms
from conftest import DATA, read_tsv

CMS = "https://www.cms.gov/files/zip/"
URLS = {
    "icd10cm-fy2026": CMS + "2026-code-descriptions-tabular-order.zip",
    "icd10cm-fy2027": CMS + "2027-code-descriptions-tabular-order.zip",
    "hcpcs-2027-jan": CMS + "january-2027-alpha-numeric-hcpcs-file.zip",
}
OUTPUTS = [
    "icd10cm/fy2026.tsv",
    "icd10cm/fy2027.tsv",
    "icd10cm/fy2026-to-fy2027.tsv",
    "hcpcs/hcpcs2027-jan.tsv",
]
# Exact text from the captured pages (research/claims-domain-2026-12/sources, spans S63, S43, S64, S19, S20, S80).
QUOTES = [
    "Copyright protection under this title is not available for any work of the United States Government",
    "The official update of the HCPCS code system is available as a public use file below.",
    "This release replaces the FY26, April 1, 2026, release",
    "0 if the code is a “header” –not valid for HIPAA-covered transactions.",
    "1 if the code is valid for submission for HIPAA-covered transactions.",
    "Any other use violates the AMA copyright.",
]


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def test_sources_json_records_url_date_and_sha256() -> None:
    doc = json.loads((DATA / "SOURCES.json").read_text(encoding="utf-8"))
    by_name = {s["name"]: s for s in doc["sources"]}
    assert set(by_name) == set(URLS)
    for name, url in URLS.items():
        s = by_name[name]
        assert s["url"] == url
        assert len(s["sha256"]) == 64 and set(s["sha256"]) <= set("0123456789abcdef")
        assert s["retrieved"] == "2026-12-09" and s["bytes"] > 1_000_000


def test_output_checksums_match_sources_json() -> None:
    doc = json.loads((DATA / "SOURCES.json").read_text(encoding="utf-8"))
    assert set(doc["outputs"]) == set(OUTPUTS)
    for rel, meta in doc["outputs"].items():
        assert sha(DATA / rel) == meta["sha256"], rel
        assert (DATA / rel).stat().st_size == meta["bytes"], rel


def _mini_zip(order_name: str, lines: list[str]) -> bytes:
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("Code Descriptions/" + order_name, "\r\n".join(lines) + "\r\n")
        z.writestr("Code Descriptions/other.pdf", b"%PDF")
    return buf.getvalue()


def _order_line(n: int, code: str, flag: str, short: str, long: str) -> str:
    return f"{n:05d} {code:<7} {flag} {short:<60} {long}"


def test_build_is_deterministic_and_normalises(tmp_path: Path) -> None:
    lines = [
        _order_line(1, "S72", "0", "Fracture of femur", "Fracture of femur"),
        _order_line(2, "S72001", "0", "Fracture of neck", "Fracture of neck"),
        _order_line(3, "S72001A", "1", "Fx neck, init", "Fracture of neck, initial"),
        _order_line(4, "S7200", "0", "Five char header", "Five char header"),
    ]
    blob = _mini_zip("icd10cm_order_2026.txt", lines)
    first = fetch_cms.icd_rows_from_zip(blob, 2026)
    second = fetch_cms.icd_rows_from_zip(blob, 2026)
    assert first == second
    text = fetch_cms.render_icd_tsv(first)
    assert text == fetch_cms.render_icd_tsv(second)
    assert text == (
        "code\tcode_dotted\tbillable\tshort_description\n"
        "S72\tS72\t0\tFracture of femur\n"
        "S72001\tS72.001\t0\tFracture of neck\n"
        "S72001A\tS72.001A\t1\tFx neck, init\n"
    )  # the 5-character header S7200 is cut (derivable from the billable codes)


def test_checksum_verification_detects_a_changed_file(tmp_path: Path) -> None:
    p = tmp_path / "x.zip"
    p.write_bytes(b"abc")
    good = hashlib.sha256(b"abc").hexdigest()
    fetch_cms.verify_sha256(p, good)
    with pytest.raises(fetch_cms.ChecksumMismatch):
        fetch_cms.verify_sha256(p, "0" * 64)


def test_rebuild_from_cached_downloads_is_byte_identical(tmp_path: Path) -> None:
    cache = Path(os.environ.get("CLAIMS_DATA_CACHE", DATA / "fetch" / ".cache"))
    if not cache.is_dir():
        pytest.skip("no download cache; run `python data/fetch/fetch_cms.py fetch` to enable this check")
    out = tmp_path / "data"
    fetch_cms.build(cache, out)
    for rel in OUTPUTS:
        assert (out / rel).read_bytes() == (DATA / rel).read_bytes(), rel


def test_licenses_md_quotes_the_captured_pages_verbatim() -> None:
    text = (DATA / "LICENSES.md").read_text(encoding="utf-8")
    for quote in QUOTES:
        assert quote in text, quote
    for url in URLS.values():
        assert url in text


def test_vendored_data_stays_inside_the_size_budget() -> None:
    total = sum(p.stat().st_size for p in DATA.rglob("*") if p.is_file() and ".cache" not in p.parts and "__pycache__" not in p.parts)
    assert total <= 13_000_000, total  # "about 12 MB"; the cut is documented in LICENSES.md
