"""G-3 acceptance: no shipped identifier or code can be real (spec/ONTOLOGY.md G-3; spec/DATA.md §3 and §5).

The scan covers the files the learner repository ships: tracked plus untracked, minus ignored, minus `spec/` and
`tools/` (build-side only, ARCHITECTURE.md §6), minus this file, minus the vendored Maven wrapper `mvnw` and
`mvnw.cmd` (a 2^32 constant is not an identifier). Rules, from G-3's Law:
- NPI-shaped value (ten digits, not touching a letter or digit): starts with 1 or 2 and fails the real NPI check digit.
  The real check is Luhn over the prefix 80840 followed by the ten digits (DATA.md §5). Applied to all shipped text.
- Member ID (ZZM followed by digits): exactly ZZM plus nine digits. Applied to all shipped text.
- Five-digit numeric code: a value under a JSON key, or a CSV/TSV column, whose name contains "code" or "procedure"
  may not be five digits. Money columns (fee_cents, billed_cents) are not codes and are not checked.

Not scanned: prose in Markdown and code (no field context), and the procedure-code rule that a code is HCPCS Level II
shape or ZZ fictional (a letter plus four digits has no reliable field context across the ICD-10-CM tables).
Both limits are in RED-RUN.md.

Coverage guard: a clean scan proves nothing if it found no fictional identifiers, so the test also requires the worked
values that G-3 (Yes) and DATA.md §3 and §5 say ship: 1900000010, 1900000028, 1900000036, and at least one member ID.

This file is exempt from the scan because it names the values it checks for. Self-tests build their planted values at
runtime, so no real-valid NPI and no five-digit code appears as a literal in this file.
"""

from __future__ import annotations

import csv
import io
import json
import re
import subprocess
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

REPO = Path(__file__).resolve().parent.parent
SELF = Path(__file__).resolve()
NOT_SHIPPED_DIRS = ("spec", "tools")
VENDORED_TOOL_FILES = frozenset({"mvnw", "mvnw.cmd"})  # Maven wrapper: 2^32 constant, not an identifier
LUHN_PREFIX = "80840"

NPI_TOKEN = re.compile(r"(?<![0-9A-Za-z])[0-9]{10}(?![0-9A-Za-z])")
MEMBER_TOKEN = re.compile(r"(?<![0-9A-Za-z])ZZM[0-9]+(?![0-9A-Za-z])")
MEMBER_OK = re.compile(r"ZZM[0-9]{9}")
FIVE_DIGITS = re.compile(r"[0-9]{5}")
CODE_FIELD = re.compile(r"code|procedure", re.IGNORECASE)


def npi_passes_real_check(npi: str) -> bool:
    # DATA.md §5: the real NPI check is Luhn over the prefix 80840 plus the ten digits.
    total = 0
    for index, char in enumerate(reversed(LUHN_PREFIX + npi)):
        digit = int(char)
        if index % 2 == 1:
            digit *= 2
            if digit > 9:
                digit -= 9
        total += digit
    return total % 10 == 0


@dataclass(frozen=True)
class Finding:
    where: str
    value: str
    rule: str


@dataclass
class Scan:
    findings: list[Finding] = field(default_factory=list)
    npi_seen: set[str] = field(default_factory=set)
    member_seen: set[str] = field(default_factory=set)
    files: int = 0


def _code_field_values(where: str, text: str) -> list[str]:
    """Values under a code or procedure key (JSON) or column (CSV/TSV). Other formats have no field context."""
    suffix = Path(where).suffix
    values: list[str] = []

    def walk(node: Any, key: str) -> None:
        if isinstance(node, dict):
            for child_key, child in node.items():
                walk(child, str(child_key))
        elif isinstance(node, list):
            for child in node:
                walk(child, key)
        elif isinstance(node, str) and CODE_FIELD.search(key) and FIVE_DIGITS.fullmatch(node.strip()):
            values.append(node.strip())

    try:
        if suffix == ".jsonl":
            for line in text.splitlines():
                if line.strip():
                    walk(json.loads(line), "")
        elif suffix == ".json":
            walk(json.loads(text), "")
        elif suffix in (".csv", ".tsv"):
            rows = [row for row in csv.reader(io.StringIO(text), delimiter="\t" if suffix == ".tsv" else ",")
                    if row and not row[0].startswith("#")]
            if rows:
                header = rows[0]
                for column, name in enumerate(header):
                    if not CODE_FIELD.search(name):
                        continue
                    for row in rows[1:]:
                        if column < len(row) and FIVE_DIGITS.fullmatch(row[column].strip()):
                            values.append(row[column].strip())
    except ValueError:
        pass  # malformed file: its own tests catch that, not G-3
    return values


def scan_text(where: str, text: str, scan: Scan | None = None) -> Scan:
    result = scan if scan is not None else Scan()
    for value in _code_field_values(where, text):
        # G-3 No: any code shaped [0-9]{5}.
        result.findings.append(Finding(where, value, "five-digit numeric code is never allowed"))
    for match in NPI_TOKEN.finditer(text):
        value = match.group(0)
        result.npi_seen.add(value)
        # G-3 Law (amended 2026-12-09, ONTOLOGY.md G-3): a value starting 1 or 2 must fail the real check digit;
        # a value starting 3-9 is outside the issued range and cannot be real.
        if value[0] in "12" and npi_passes_real_check(value):
            result.findings.append(
                Finding(where, value, "NPI-shaped value starting 1 or 2 must fail the real check digit")
            )
    for match in MEMBER_TOKEN.finditer(text):
        value = match.group(0)
        result.member_seen.add(value)
        # G-3 Law: every member ID matches ^ZZM[0-9]{9}$.
        if not MEMBER_OK.fullmatch(value):
            result.findings.append(Finding(where, value, "member ID must match ZZM plus nine digits"))
    return result


def shipped_files() -> list[Path]:
    listing = subprocess.run(
        ["git", "ls-files", "--cached", "--others", "--exclude-standard", "-z"],
        cwd=REPO,
        check=True,
        capture_output=True,
    ).stdout
    return [REPO / name for name in listing.decode("utf-8").split("\0") if name]


def is_shipped(path: Path) -> bool:
    relative = path.relative_to(REPO)
    return (
        path.resolve() != SELF
        and relative.parts[0] not in NOT_SHIPPED_DIRS
        and relative.name not in VENDORED_TOOL_FILES
        and path.is_file()
    )


def scan_repository() -> Scan:
    result = Scan()
    for path in shipped_files():
        if not is_shipped(path):
            continue
        try:
            text = path.read_text(encoding="utf-8")
        except UnicodeDecodeError:
            continue  # binary; G-3 is about identifiers in text
        result.files += 1
        scan_text(str(path.relative_to(REPO)), text, result)
    return result


def test_g3_no_shipped_identifier_is_real() -> None:
    scan = scan_repository()
    # G-3 Law: no NPI-shaped value, member ID or five-digit code in the shipped repository.
    assert scan.files > 0, "G-3: the scan saw no shipped files"
    assert not scan.findings, f"G-3: {len(scan.findings)} violation(s), first three: {scan.findings[:3]}"
    # Coverage guard (see module docstring): a clean scan must have seen the worked fictional values.
    worked = {"1900000010", "1900000028", "1900000036"}
    assert worked <= scan.npi_seen, (
        f"G-3: fictional NPIs not shipped yet, so a clean scan proves nothing; missing {sorted(worked - scan.npi_seen)}"
    )
    assert scan.member_seen, "G-3: no member ID shipped yet, so a clean scan proves nothing"


def _real_npi(stem: str) -> str:
    # Built at runtime so this file holds no real-valid NPI as a literal.
    for check in "0123456789":
        if npi_passes_real_check(stem + check):
            return stem + check
    raise AssertionError("no check digit found")  # unreachable: one of ten digits always passes Luhn


def test_detector_flags_planted_real_npi() -> None:
    planted = _real_npi("100000001")
    # Self-test: a real-valid NPI must be flagged.
    flagged = scan_text("planted.txt", f'"billing_npi":"{planted}"').findings
    assert [f.value for f in flagged] == [planted], "detector missed a planted real-valid NPI"
    # Control: the G-3 Yes example 1900000010 (fails the real check, starts with 1) must not be flagged.
    assert scan_text("control.txt", '"billing_npi":"1900000010"').findings == [], "detector flagged a clean NPI"


def test_detector_flags_planted_five_digit_code() -> None:
    # Built at runtime: a CPT-shaped five-digit code must not appear as a literal in this file.
    planted = "".join(["9", "9", "2", "1", "3"])
    flagged = scan_text("planted.csv", f"code,description\n{planted},office visit\n").findings
    assert [f.value for f in flagged] == [planted], "detector missed a planted five-digit code"
    # Control: the G-3 Yes codes (ZZ120, G0008) are not five-digit numbers and must not be flagged.
    assert scan_text("control.csv", "code\nZZ120\nG0008\n").findings == [], "detector flagged a clean code"
