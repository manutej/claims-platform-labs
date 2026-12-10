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
import hashlib
import io
import json
import os
import re
import subprocess
import sys
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

REPO = Path(__file__).resolve().parent.parent
SELF = Path(__file__).resolve()
REFERENCE = REPO / "data"
FIXTURE_CLAIMS = REPO / "data" / "fixtures" / "claims.jsonl"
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


# ---------------------------------------------------------------------------------------------------------------------
# G-1, G-4, G-5: whole-run laws (spec/ONTOLOGY.md G-1, G-4, G-5; spec/BUILD-PLAN.md cells 3.5 and 3.6).
#
# The stages run as their console scripts do: `main(argv)` of claims_intake.cli and claims_coding.cli, with R-1 flags
# and stdin (spec/WAVE2-RULINGS.md R-1). Each stage runs in a child interpreter, so PYTHONPATH decides which source is
# tested, and PYTHONHASHSEED and the forced run date belong to one run. RUNNER is the only addition to the product
# call: when LAB_FORCED_DATE is set, the child's clock answers that date.
# ---------------------------------------------------------------------------------------------------------------------

RUNNER = """
import datetime as _dt, importlib, os, sys, time as _time
_forced = os.environ.get("LAB_FORCED_DATE")
if _forced:
    _day = _dt.date.fromisoformat(_forced)
    class _FrozenDate(_dt.date):
        @classmethod
        def today(cls):
            return cls(_day.year, _day.month, _day.day)
    class _FrozenDatetime(_dt.datetime):
        @classmethod
        def now(cls, tz=None):
            return cls(_day.year, _day.month, _day.day, 12, tzinfo=tz)
        @classmethod
        def utcnow(cls):
            return cls(_day.year, _day.month, _day.day, 12)
    _dt.date = _FrozenDate
    _dt.datetime = _FrozenDatetime
    _time.time = lambda: _dt.datetime(_day.year, _day.month, _day.day, 12, tzinfo=_dt.timezone.utc).timestamp()
sys.exit(importlib.import_module(sys.argv[1]).main(sys.argv[2:]))
"""

CLAIM_ID_FIRST = "CLM-2026-000001"  # data/fixtures/claims.jsonl:1: DOS 2025-10-07, diagnosis M722
RUN_DATES = ("1999-01-01", "2026-12-09", "2031-01-01")  # G-1: any run date, including one after FY2027 starts
CANARIES = ("ZZM000000027", "1998-09-09", "M722", "G4733", "I10", "ZZ203", "1900000101")  # claims.jsonl:1 claim content


@dataclass(frozen=True)
class StageRun:
    stdout: bytes
    stderr: bytes
    rejects: bytes
    returncode: int


def _run_stage(module: str, rejects: Path, stdin: bytes, *, seed: str, forced: str | None) -> StageRun:
    env = {key: value for key, value in os.environ.items() if key != "LAB_FORCED_DATE"}
    env["PYTHONHASHSEED"] = seed
    if forced is not None:
        env["LAB_FORCED_DATE"] = forced
    rejects.parent.mkdir(parents=True, exist_ok=True)
    rejects.touch()
    args = ["--reference", str(REFERENCE), "--rejects", str(rejects)]
    done = subprocess.run(
        [sys.executable, "-c", RUNNER, module, *args],
        input=stdin, capture_output=True, env=env, cwd=REPO, check=False,
    )
    return StageRun(done.stdout, done.stderr, rejects.read_bytes(), done.returncode)


def _pipeline(workdir: Path, claims: bytes, *, seed: str, forced: str | None) -> tuple[StageRun, StageRun]:
    """Intake then coding, each with its own rejects file. Returns (intake, coding)."""
    intake = _run_stage("claims_intake.cli", workdir / "intake-rejects.jsonl", claims, seed=seed, forced=forced)
    coding = _run_stage("claims_coding.cli", workdir / "coding-rejects.jsonl", intake.stdout, seed=seed, forced=forced)
    return intake, coding


def _ids(data: bytes) -> list[str]:
    return [str(json.loads(line)["claim_id"]) for line in data.decode("utf-8").splitlines() if line.strip()]


def _in_order(ids: list[str], reference: list[str]) -> bool:
    """G-5: every id appears once, and in the order it has in the reference list."""
    position = {claim_id: index for index, claim_id in enumerate(reference)}
    indices = [position[claim_id] for claim_id in ids]
    return indices == sorted(indices) and len(set(ids)) == len(ids)


def test_g1_output_is_independent_of_run_date(tmp_path: Path) -> None:
    claims = FIXTURE_CLAIMS.read_bytes()
    runs = {day: _pipeline(tmp_path / day, claims, seed="1", forced=day) for day in RUN_DATES}
    for day, (intake, coding) in runs.items():
        assert intake.returncode == 0 and coding.returncode == 0, (
            f"G-1: a stage failed on run date {day}: {coding.stderr[:200]!r}"
        )
    base_intake, base_coding = runs[RUN_DATES[0]]
    for day in RUN_DATES[1:]:
        intake, coding = runs[day]
        assert intake.stdout == base_intake.stdout and intake.rejects == base_intake.rejects, (
            f"G-1: intake output changed with the run date ({day} against {RUN_DATES[0]})"
        )
        assert coding.stdout == base_coding.stdout and coding.rejects == base_coding.rejects, (
            f"G-1: coding output changed with the run date ({day} against {RUN_DATES[0]})"
        )
    # G-1 Yes, on fixture data: DOS 2025-10-07 is inside FY2026 (data/icd10cm/releases.json: effective 2025-10-01 to
    # 2026-09-30), where M722 is billable (data/icd10cm/fy2026.tsv:19245, billable 1). Judged against FY2026 on any run date.
    _, coding_2031 = runs["2031-01-01"]
    accepted = {str(r["claim_id"]): r for r in map(json.loads, coding_2031.stdout.decode("utf-8").splitlines())}
    witness = accepted.get(CLAIM_ID_FIRST)
    assert witness is not None, (
        f"G-1: {CLAIM_ID_FIRST} is not coded on run date 2031-01-01; rejects: {coding_2031.rejects[:200]!r}"
    )
    assert witness["coding"]["release_id"] == "icd10cm-fy2026", (
        f"G-1: {CLAIM_ID_FIRST} with DOS 2025-10-07 judged against {witness['coding']['release_id']}, not icd10cm-fy2026"
    )


def test_g4_canary_values_never_reach_logs(tmp_path: Path) -> None:
    first = json.loads(FIXTURE_CLAIMS.read_text(encoding="utf-8").splitlines()[0])
    first["provider"]["identifier"]["value"] = "3900000101"  # G-3 Yes shape: starts with 3, so INT-1 refuses it
    line = json.dumps(first, separators=(",", ":")).encode("utf-8") + b"\n"
    intake = _run_stage("claims_intake.cli", tmp_path / "intake-rejects.jsonl", line, seed="1", forced=None)
    assert intake.returncode == 0, f"G-4: intake exited {intake.returncode}"
    # G-4 Yes: `WARN intake reject claim_id=... law=...`, one line for the one refusal, nothing else.
    expected_line = f"WARN intake reject claim_id={CLAIM_ID_FIRST} law=INT-1"
    assert intake.stderr.decode("utf-8").splitlines() == [expected_line], (
        f"G-4: a log line carries more than IDs and the law: {intake.stderr[:300]!r}"
    )
    for canary in CANARIES:
        assert canary.encode("utf-8") not in intake.stderr, f"G-4: claim content {canary} reached the intake log"
    # A malformed copy of the same record: the message names the input line, never its content.
    truncated = line[: line.index(b"ZZM") + 12]
    intake_bad = _run_stage("claims_intake.cli", tmp_path / "intake-bad.jsonl", truncated, seed="1", forced=None)
    coding_bad = _run_stage("claims_coding.cli", tmp_path / "coding-bad.jsonl", truncated, seed="1", forced=None)
    for name, run in (("intake", intake_bad), ("coding", coding_bad)):
        assert run.returncode == 1 and run.stderr, f"G-4: {name} did not report the malformed line"
        for canary in CANARIES:
            assert canary.encode("utf-8") not in run.stderr, f"G-4: claim content {canary} reached the {name} log"


def test_g5_two_runs_are_byte_identical(tmp_path: Path) -> None:
    claims = FIXTURE_CLAIMS.read_bytes()
    # Two processes with different hash seeds, so a set iterated in hash order would differ between them.
    first = _pipeline(tmp_path / "run-a", claims, seed="1", forced=None)
    second = _pipeline(tmp_path / "run-b", claims, seed="2", forced=None)

    def digests(run: tuple[StageRun, StageRun]) -> dict[str, str]:
        intake, coding = run
        outputs = {
            "intake.jsonl": intake.stdout,
            "intake-rejects.jsonl": intake.rejects,
            "coding.jsonl": coding.stdout,
            "coding-rejects.jsonl": coding.rejects,
        }
        return {name: hashlib.sha256(data).hexdigest() for name, data in outputs.items()}

    differing = [name for name, digest in digests(first).items() if digest != digests(second)[name]]
    assert not differing, f"G-5: two runs of the same input differ in {differing}"
    # G-5 Law: output order equals input order. Intake keeps input order; coding keeps intake's order.
    input_ids = [str(json.loads(line)["id"]) for line in claims.decode("utf-8").splitlines() if line.strip()]
    intake_ids = _ids(first[0].stdout)
    coding_ids = _ids(first[1].stdout)
    assert _in_order(intake_ids, input_ids), "G-5: intake output is not in input order"
    assert coding_ids, "G-5: coding emitted no claims, so the two-run check proves nothing"
    assert _in_order(coding_ids, intake_ids), "G-5: coding output is not in the order of its input"


# G-1 source half (W3-4): no Python product source reads the clock. A date.today() at module level that never reaches
# output would pass every output test, so the scan covers every line of the product sources, not only the output path.
CLOCK_READ_PY = re.compile(r"\.(today|now|utcnow)\(|\btime\.(time|time_ns|monotonic)\(")


def test_g1_no_python_product_source_reads_the_clock() -> None:
    reads: list[str] = []
    roots = sorted((REPO / "parts").glob("*/src")) + [REPO / "libs" / "contract-py" / "src"]
    for root in roots:
        for path in sorted(root.rglob("*.py")):
            for number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), start=1):
                if CLOCK_READ_PY.search(line):
                    reads.append(f"{path.relative_to(REPO)}:{number}: {line.strip()}")
    assert roots, "G-1: no Python product source roots found"
    assert not reads, f"G-1: Python product source reads the system clock: {reads}"
