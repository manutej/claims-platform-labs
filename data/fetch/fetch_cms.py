"""Fetch and normalise the CMS reference data for the claims platform.

Python 3.12, standard library only, clean under ``mypy --strict``.

Sources (all US Government works, see data/LICENSES.md):
  * ICD-10-CM FY2026 and FY2027 "code descriptions in tabular order" zips (the order file
    carries the valid-for-billing flag).
  * HCPCS Level II, January 2027 alpha-numeric file.

Commands (run from anywhere)::

    python data/fetch/fetch_cms.py fetch    # download to data/fetch/.cache, pin url/date/sha256
    python data/fetch/fetch_cms.py build    # normalise the cached zips into data/**/*.tsv
    python data/fetch/fetch_cms.py verify   # check cache and outputs against data/SOURCES.json

Learners never need to run this: the normalised tables are vendored. It is the maintainer path.
"""

from __future__ import annotations

import argparse
import datetime
import hashlib
import io
import json
import re
import sys
import time
import urllib.error
import urllib.request
import zipfile
from dataclasses import dataclass
from pathlib import Path
from typing import Final, NamedTuple

DATA_DIR: Final[Path] = Path(__file__).resolve().parent.parent
DEFAULT_CACHE: Final[Path] = Path(__file__).resolve().parent / ".cache"
SOURCES_JSON: Final[str] = "SOURCES.json"
USER_AGENT: Final[str] = "pursuit-path-courseware-data-fetch/1.0 (teaching repository)"

CMS_FILES: Final[str] = "https://www.cms.gov/files/zip/"


@dataclass(frozen=True)
class Source:
    name: str
    url: str


SOURCES: Final[tuple[Source, ...]] = (
    Source("icd10cm-fy2026", CMS_FILES + "2026-code-descriptions-tabular-order.zip"),
    Source("icd10cm-fy2027", CMS_FILES + "2027-code-descriptions-tabular-order.zip"),
    Source("hcpcs-2027-jan", CMS_FILES + "january-2027-alpha-numeric-hcpcs-file.zip"),
)

# Output files, relative to the data directory.
OUT_FY2026: Final[str] = "icd10cm/fy2026.tsv"
OUT_FY2027: Final[str] = "icd10cm/fy2027.tsv"
OUT_DIFF: Final[str] = "icd10cm/fy2026-to-fy2027.tsv"
OUT_HCPCS: Final[str] = "hcpcs/hcpcs2027-jan.tsv"
OUTPUTS: Final[tuple[str, ...]] = (OUT_FY2026, OUT_FY2027, OUT_DIFF, OUT_HCPCS)

# Header rows of these lengths are dropped to stay inside the size budget. They are fully derivable:
# a dropped header is a proper prefix of at least one kept billable code.
DROPPED_HEADER_LENGTHS: Final[frozenset[int]] = frozenset({5})


class ChecksumMismatch(Exception):
    """A downloaded or generated file does not match the sha256 pinned in SOURCES.json."""


class FormatError(Exception):
    """A source file does not have the layout the CMS record description promises."""


# --------------------------------------------------------------------------------------
# Checksums and downloads
# --------------------------------------------------------------------------------------


def sha256_bytes(blob: bytes) -> str:
    return hashlib.sha256(blob).hexdigest()


def sha256_file(path: Path) -> str:
    return sha256_bytes(path.read_bytes())


def verify_sha256(path: Path, expected: str) -> None:
    actual = sha256_file(path)
    if actual != expected:
        raise ChecksumMismatch(f"{path.name}: sha256 {actual} != pinned {expected}")


def download(url: str, attempts: int = 3) -> bytes:
    request = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    last: Exception | None = None
    for attempt in range(1, attempts + 1):
        try:
            with urllib.request.urlopen(request, timeout=120) as response:  # noqa: S310 (https URLs above)
                body: bytes = response.read()
            if not body.startswith(b"PK"):
                raise FormatError(f"{url} did not return a zip file")
            return body
        except (urllib.error.URLError, TimeoutError, FormatError) as exc:
            last = exc
            time.sleep(2 * attempt)
    raise RuntimeError(f"download failed after {attempts} attempts: {url}: {last}")


def read_json(path: Path) -> dict[str, object]:
    if not path.exists():
        return {}
    loaded: object = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(loaded, dict):
        raise FormatError(f"{path} is not a JSON object")
    return {str(k): v for k, v in loaded.items()}


def write_json(path: Path, doc: dict[str, object]) -> None:
    path.write_text(json.dumps(doc, indent=2, sort_keys=True) + "\n", encoding="utf-8")


def _entries(doc: dict[str, object]) -> dict[str, dict[str, object]]:
    raw = doc.get("sources", [])
    out: dict[str, dict[str, object]] = {}
    if isinstance(raw, list):
        for item in raw:
            if isinstance(item, dict):
                out[str(item["name"])] = {str(k): v for k, v in item.items()}
    return out


def fetch(cache: Path, data_dir: Path = DATA_DIR, update: bool = False, today: str | None = None) -> None:
    """Download every source into ``cache`` and pin url/date/sha256 in SOURCES.json.

    On later runs the sha256 is checked against the pinned value; a mismatch raises
    ``ChecksumMismatch`` unless ``update`` is set (CMS re-issued a file: re-pin on purpose).
    """
    cache.mkdir(parents=True, exist_ok=True)
    doc = read_json(data_dir / SOURCES_JSON)
    pinned = _entries(doc)
    stamp = today or datetime.date.today().isoformat()
    for source in SOURCES:
        target = cache / f"{source.name}.zip"
        entry = pinned.get(source.name)
        if not target.exists():
            target.write_bytes(download(source.url))
        digest = sha256_file(target)
        if entry is not None and entry["sha256"] != digest:
            if not update:
                raise ChecksumMismatch(
                    f"{source.name}: downloaded sha256 {digest} != pinned {entry['sha256']} "
                    "(CMS may have re-issued the file; review, then re-run with --update)"
                )
            entry = None
        if entry is None:
            pinned[source.name] = {
                "name": source.name,
                "url": source.url,
                "retrieved": stamp,
                "bytes": target.stat().st_size,
                "sha256": digest,
            }
    doc["schema"] = 1
    doc["sources"] = [pinned[s.name] for s in SOURCES]
    write_json(data_dir / SOURCES_JSON, doc)


# --------------------------------------------------------------------------------------
# ICD-10-CM
# --------------------------------------------------------------------------------------


class IcdRow(NamedTuple):
    code: str  # no dot
    billable: bool
    short: str
    long: str


def dotted(code: str) -> str:
    """ICD-10-CM prints a dot after the third character; the files omit it."""
    return code if len(code) <= 3 else f"{code[:3]}.{code[3:]}"


def parse_icd_order_line(line: str) -> IcdRow:
    """Fixed width per the order-file layout: cols 1-5 order, 7-13 code, 15 flag, 17-76 short, 78- long."""
    if len(line) < 77 or line[5] != " " or line[13] != " " or line[15] != " ":
        raise FormatError(f"unexpected order-file line: {line!r}")
    flag = line[14]
    if flag not in ("0", "1"):
        raise FormatError(f"bad valid-for-billing flag {flag!r}: {line!r}")
    code = line[6:13].strip()
    if not re.fullmatch(r"[A-Z][0-9A-Z]{2,6}", code):
        raise FormatError(f"bad code {code!r}")
    short = line[16:76].strip()
    long = line[77:].strip()
    if "\t" in short or "\t" in long or not short:
        raise FormatError(f"bad description for {code}")
    return IcdRow(code, flag == "1", short, long)


def _zip_member(blob: bytes, pattern: str) -> str:
    """Read the single zip member whose name matches ``pattern`` (never extracts to disk)."""
    with zipfile.ZipFile(io.BytesIO(blob)) as archive:
        names = [n for n in archive.namelist() if re.search(pattern, n)]
        if len(names) != 1:
            raise FormatError(f"expected one member matching {pattern!r}, found {names}")
        raw = archive.read(names[0])
    return raw.decode("utf-8")


def icd_rows_from_zip(blob: bytes, year: int) -> list[IcdRow]:
    """All billable rows plus the header rows that survive the size cut, in order-file order."""
    text = _zip_member(blob, rf"icd10cm_order_{year}\.txt$")
    rows: list[IcdRow] = []
    for line in text.splitlines():
        if not line.strip():
            continue
        row = parse_icd_order_line(line)
        if row.billable or len(row.code) not in DROPPED_HEADER_LENGTHS:
            rows.append(row)
    codes = [r.code for r in rows]
    if len(codes) != len(set(codes)):
        raise FormatError(f"duplicate codes in FY{year} order file")
    return rows


def render_icd_tsv(rows: list[IcdRow]) -> str:
    lines = ["code\tcode_dotted\tbillable\tshort_description"]
    lines += [f"{r.code}\t{dotted(r.code)}\t{int(r.billable)}\t{r.short}" for r in rows]
    return "\n".join(lines) + "\n"


def icd_diff(old: list[IcdRow], new: list[IcdRow]) -> list[tuple[str, str, str, str]]:
    """Change table over billable codes: added, deleted (no longer billable), revised text.

    A "deleted" code can still exist in the new year as a header (it was expanded); old text is kept,
    new text is empty. Text is the short description, or the long one when only that changed.
    """
    old_b = {r.code: r for r in old if r.billable}
    new_b = {r.code: r for r in new if r.billable}
    changes: list[tuple[str, str, str, str]] = []
    for code in sorted(new_b.keys() - old_b.keys()):
        changes.append(("added", code, "", new_b[code].short))
    for code in sorted(old_b.keys() - new_b.keys()):
        changes.append(("deleted", code, old_b[code].short, ""))
    for code in sorted(old_b.keys() & new_b.keys()):
        a, b = old_b[code], new_b[code]
        if a.short != b.short:
            changes.append(("revised", code, a.short, b.short))
        elif a.long != b.long:
            changes.append(("revised", code, a.long, b.long))
    order = {"added": 0, "deleted": 1, "revised": 2}
    return sorted(changes, key=lambda c: (order[c[0]], c[1]))


def render_diff_tsv(changes: list[tuple[str, str, str, str]]) -> str:
    lines = ["change\tcode\told_text\tnew_text"]
    lines += ["\t".join(c) for c in changes]
    return "\n".join(lines) + "\n"


# --------------------------------------------------------------------------------------
# HCPCS Level II
# --------------------------------------------------------------------------------------


class HcpcsRow(NamedTuple):
    code: str
    short: str
    added: str  # ISO date
    effective: str
    terminated: str  # empty while active


LEVEL2_CODE: Final[re.Pattern[str]] = re.compile(r"[A-CE-V][0-9]{4}")


def _iso(yyyymmdd: str) -> str:
    stripped = yyyymmdd.strip()
    if not stripped:
        return ""
    if not re.fullmatch(r"\d{8}", stripped):
        raise FormatError(f"bad date {yyyymmdd!r}")
    return f"{stripped[:4]}-{stripped[4:6]}-{stripped[6:]}"


def hcpcs_rows_from_zip(blob: bytes) -> list[HcpcsRow]:
    """Procedure records (record id 3) of the contractor file, Level II letter codes only.

    Layout (HCPC2027_recordlayout.txt): code 1-5, record id 11, short description 92-119, code added
    269-276, action effective 277-284, termination 285-292. Excluded on purpose: modifier records
    (ids 7/8), continuation lines (4/8), and any code that is not letter plus four digits. Numeric
    (CPT, AMA) codes must not appear in the CMS alpha-numeric file; if one does we stop rather than
    ship it. D-series codes are the ADA's CDT and are skipped.
    """
    text = _zip_member(blob, r"HCPC\d{4}_[A-Z]{3}_ANWEB\.txt$")
    rows: list[HcpcsRow] = []
    for line in text.splitlines():
        if line[10:11] != "3":
            continue
        if len(line) < 293:
            raise FormatError(f"short HCPCS procedure record: {line!r}")
        code = line[0:5]
        if code.startswith("D"):
            continue
        if not LEVEL2_CODE.fullmatch(code):
            raise FormatError(f"non-Level-II code in the alpha-numeric file: {code!r}")
        short = line[91:119].strip()
        if not short or "\t" in short:
            raise FormatError(f"bad HCPCS short description for {code}: {short!r}")
        rows.append(HcpcsRow(code, short, _iso(line[268:276]), _iso(line[276:284]), _iso(line[284:292])))
    codes = [r.code for r in rows]
    if not rows or len(codes) != len(set(codes)):
        raise FormatError("HCPCS file is empty or has duplicate codes")
    return rows


def render_hcpcs_tsv(rows: list[HcpcsRow]) -> str:
    lines = ["code\tshort_description\tadded\teffective\tterminated"]
    lines += ["\t".join(r) for r in rows]
    return "\n".join(lines) + "\n"


# --------------------------------------------------------------------------------------
# Build and verify
# --------------------------------------------------------------------------------------


def build(cache: Path, out: Path) -> dict[str, str]:
    """Normalise the cached zips into ``out``; return ``{relative path: text}`` as written."""
    blobs = {s.name: (cache / f"{s.name}.zip").read_bytes() for s in SOURCES}
    icd26 = icd_rows_from_zip(blobs["icd10cm-fy2026"], 2026)
    icd27 = icd_rows_from_zip(blobs["icd10cm-fy2027"], 2027)
    hcpcs = hcpcs_rows_from_zip(blobs["hcpcs-2027-jan"])
    texts = {
        OUT_FY2026: render_icd_tsv(icd26),
        OUT_FY2027: render_icd_tsv(icd27),
        OUT_DIFF: render_diff_tsv(icd_diff(icd26, icd27)),
        OUT_HCPCS: render_hcpcs_tsv(hcpcs),
    }
    for rel, text in texts.items():
        target = out / rel
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(text.encode("utf-8"))
    return texts


def pin_outputs(data_dir: Path) -> None:
    doc = read_json(data_dir / SOURCES_JSON)
    doc["outputs"] = {
        rel: {
            "bytes": (data_dir / rel).stat().st_size,
            "rows": (data_dir / rel).read_text(encoding="utf-8").count("\n") - 1,
            "sha256": sha256_file(data_dir / rel),
        }
        for rel in OUTPUTS
    }
    write_json(data_dir / SOURCES_JSON, doc)


def verify(cache: Path, data_dir: Path = DATA_DIR) -> list[str]:
    """Return a list of problems (empty means everything matches the pinned values)."""
    doc = read_json(data_dir / SOURCES_JSON)
    problems: list[str] = []
    pinned = _entries(doc)
    for source in SOURCES:
        entry = pinned.get(source.name)
        if entry is None or entry.get("url") != source.url:
            problems.append(f"{source.name}: not pinned in {SOURCES_JSON}")
            continue
        zipped = cache / f"{source.name}.zip"
        if zipped.exists() and sha256_file(zipped) != entry["sha256"]:
            problems.append(f"{source.name}: cached zip does not match the pinned sha256")
    outputs = doc.get("outputs", {})
    if not isinstance(outputs, dict):
        outputs = {}
    for rel in OUTPUTS:
        meta = outputs.get(rel)
        path = data_dir / rel
        if not isinstance(meta, dict) or not path.exists():
            problems.append(f"{rel}: missing or not pinned")
        elif sha256_file(path) != meta.get("sha256"):
            problems.append(f"{rel}: sha256 differs from the pinned value")
    return problems


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("command", choices=("fetch", "build", "verify"))
    parser.add_argument("--cache", type=Path, default=DEFAULT_CACHE, help="download cache (default: data/fetch/.cache)")
    parser.add_argument("--update", action="store_true", help="fetch: accept a changed sha256 and re-pin it")
    args = parser.parse_args(argv)
    try:
        if args.command == "fetch":
            fetch(args.cache, update=args.update)
            print(f"fetched and pinned {len(SOURCES)} sources in {DATA_DIR / SOURCES_JSON}")
        elif args.command == "build":
            texts = build(args.cache, DATA_DIR)
            pin_outputs(DATA_DIR)
            for rel, text in texts.items():
                print(f"wrote {rel}: {text.count(chr(10)) - 1} rows")
        else:
            problems = verify(args.cache)
            for p in problems:
                print("PROBLEM:", p)
            print("verify: ok" if not problems else f"verify: {len(problems)} problem(s)")
            return 1 if problems else 0
    except (ChecksumMismatch, FormatError, RuntimeError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
