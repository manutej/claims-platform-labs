"""Acceptance tests for the coding stage: COD-1 to COD-5 (spec/ONTOLOGY.md, COD section).

Written from the law statements and their Yes/No examples only, plus the vendored tables under data/ where a law's
example names a code. Each expected value carries its source above it: a law ID with its Yes or No example, or a
data file line, or a DATA.md line, or a WAVE2-RULINGS.md ruling (R-n).

Product entry points (WAVE2-RULINGS.md R-2; the red cell's names, with the registry moved into codeset):
  claims_coding.normalize.normalize(raw: str) -> str                                  COD-1
  claims_coding.codeset.is_billable(code: str, table: Path) -> bool                   COD-2; COD-3 single-release form
  claims_coding.codeset.load_registry(reference: Path) -> CodeSetRegistry             COD-3 full (step 2.4)
      CodeSetRegistry.release_for(dos: str) -> Release | None, Release.id: str
  claims_coding.validate.validate_dx(code: str, dos: str, registry) -> str | None     COD-2 and COD-3 full
  claims_coding.sequencing.sequence_law(codes: list[str]) -> str | None               COD-4
  claims_coding.age.age_on(dob: str, dos: str) -> int                                 COD-5
  claims_coding.age.age_law(code: str, dob: str, dos: str, edits: Path) -> str | None COD-5
  claims_coding.cli.main, console script claims-coding (WAVE2-RULINGS.md R-1, R-5)     CLI smoke

Every check returns the ID of the refusing law, or None when the value is accepted.

COD-3 is built in two steps (BUILD-PLAN.md wave 2). The single-release form (step 2.3) is
test_cod3_single_release_form, which needs only codeset.is_billable. The two ONTOLOGY tests,
test_cod3_validity_follows_date_of_service and test_cod3_result_is_independent_of_claim_order, test the registry and
the cache key (step 2.4).

A missing entry point is an assertion failure, not an import error.
"""

from __future__ import annotations

import importlib
import importlib.util
import json
import shutil
import subprocess
import sys
from collections.abc import Callable
from pathlib import Path
from typing import Any, cast

REPO = Path(__file__).resolve().parent.parent
DATA = REPO / "data"
FY26 = DATA / "icd10cm" / "fy2026.tsv"
FY27 = DATA / "icd10cm" / "fy2027.tsv"
AGE_EDITS = DATA / "mce" / "age_edits.tsv"
EXAMPLES = REPO / "contracts" / "examples"


def _entry(module: str, attr: str) -> Callable[..., Any]:
    """Look up a product entry point by reflection; each missing piece is an assertion, not an import error."""
    try:
        found = importlib.util.find_spec(module) is not None
    except ModuleNotFoundError:
        found = False
    assert found, f"{module} does not exist yet"
    mod = importlib.import_module(module)
    assert hasattr(mod, attr), f"{module}.{attr} does not exist yet"
    return cast(Callable[..., Any], getattr(mod, attr))


def _write_releases(reference: Path, rows: list[dict[str, str]]) -> None:
    """Write icd10cm/releases.json under a reference directory, as the loader is meant to read it (DATA.md:83)."""
    (reference / "icd10cm").mkdir(parents=True, exist_ok=True)
    (reference / "icd10cm" / "releases.json").write_text(
        json.dumps(rows), encoding="utf-8"
    )


# --- COD-1 -----------------------------------------------------------------------------------------------------------


def test_cod1_seventh_character_and_placeholder_preserved() -> None:
    normalize = _entry("claims_coding.normalize", "normalize")
    # COD-1 Yes: `s72.001a` gives `S72001A`.
    assert normalize("s72.001a") == "S72001A"
    # COD-1 Yes: `T36.0X1A` gives `T360X1A` (placeholder X kept).
    assert normalize("T36.0X1A") == "T360X1A"
    # COD-1 Yes: `W01.0XXA` gives `W010XXA`.
    assert normalize("W01.0XXA") == "W010XXA"
    # COD-1 No: `S72.001A` giving `S72001` (shortened) is wrong, so the 7th character must survive.
    assert normalize("S72.001A") == "S72001A"
    # COD-1 No: `T36.0X1A` giving `T3601A` (X removed) is wrong.
    assert normalize("T36.0X1A") == "T360X1A"
    # COD-1 Law: trims whitespace.
    assert normalize("  s72.001a  ") == "S72001A"
    # Data quirk: fy2026.tsv:27635 and fy2027.tsv:27750 carry QA00101 as code_dotted `QA0.0101`. It is 7 characters
    # with a letter in position 2. COD-1 Law allows 3 to 7 characters and removes one dot, so it normalizes to QA00101.
    # R-6: confirmed as asserted; position-2 letters are data.
    assert normalize("QA0.0101") == "QA00101"


# --- COD-2 -----------------------------------------------------------------------------------------------------------


def test_cod2_header_codes_are_not_billable() -> None:
    is_billable = _entry("claims_coding.codeset", "is_billable")
    for table in (FY26, FY27):
        # COD-2 Yes: `S72001A` (flag 1, both years).
        assert is_billable("S72001A", table) is True
        # COD-2 Yes: `E1165` (flag 1, both years).
        assert is_billable("E1165", table) is True
        # COD-2 No: `S72001` (flag 0, both years) is not billable; the law says it is rejected with COD-2.
        assert is_billable("S72001", table) is False
        # COD-2 No: `T360X1` (flag 0, both years) is not billable.
        assert is_billable("T360X1", table) is False
        # DATA.md:131 (COD-2 fixture row): `A00` is a header in both years.
        assert is_billable("A00", table) is False
    # Data quirk: QA00101 is billable (flag 1) in both tables (fy2026.tsv:27635, fy2027.tsv:27750). COD-2 says only
    # the flag decides, so a letter in position 2 is not a reason to refuse it.
    assert is_billable("QA00101", FY26) is True
    assert is_billable("QA00101", FY27) is True


# --- COD-3, single-release form (step 2.3) ---------------------------------------------------------------------------


def test_cod3_single_release_form() -> None:
    """Step 2.3: with one release table, validity follows that table. Not the registry, not the date."""
    is_billable = _entry("claims_coding.codeset", "is_billable")
    # COD-3 Yes: M722 is valid in FY2026 (flag 1). DATA.md:63-64 and §2.1 measured this.
    assert is_billable("M722", FY26) is True
    # COD-3 Yes: M7221 is valid in FY2027 (flag 1).
    assert is_billable("M7221", FY27) is True
    # COD-3 No: M722 is a header in FY2027 (flag 0), so it is not valid there.
    assert is_billable("M722", FY27) is False
    # COD-3 No: M7221 is not yet in the FY2026 set, so it is not valid there.
    assert is_billable("M7221", FY26) is False


# --- COD-3, full registry and cache key (step 2.4) -------------------------------------------------------------------


def test_cod3_validity_follows_date_of_service(tmp_path: Path) -> None:
    load_registry = _entry("claims_coding.codeset", "load_registry")
    validate_dx = _entry("claims_coding.validate", "validate_dx")
    registry = load_registry(DATA)
    # COD-3 Yes: M722 on 2026-09-30 is valid (FY2026, flag 1). None means accepted.
    assert validate_dx("M722", "2026-09-30", registry) is None
    # COD-3 Yes: M7221 on 2026-10-01 is valid (FY2027).
    assert validate_dx("M7221", "2026-10-01", registry) is None
    # COD-3 No: M722 on 2026-10-01 is rejected with COD-3 (FY2027 makes it a header; billable in FY2026). R-3.
    assert validate_dx("M722", "2026-10-01", registry) == "COD-3"
    # COD-3 No: M7221 on 2026-09-30 is rejected with COD-3 (not yet in the set; billable in FY2027). R-3.
    assert validate_dx("M7221", "2026-09-30", registry) == "COD-3"
    # R-3 and DATA.md:132: I420 on 2026-11-15 (billable FY2026, header FY2027) is COD-3.
    assert validate_dx("I420", "2026-11-15", registry) == "COD-3"
    # R-3 and DATA.md:132: I4201 on 2026-08-20 (billable FY2027, not in FY2026) is COD-3.
    assert validate_dx("I4201", "2026-08-20", registry) == "COD-3"
    # R-3 (COD-2 case): S72001 is billable in no release, so it is COD-2 on either date.
    assert validate_dx("S72001", "2026-10-01", registry) == "COD-2"
    # R-3 (COD-2 case): A00 is billable in no release, so it is COD-2.
    assert validate_dx("A00", "2026-09-30", registry) == "COD-2"

    # COD-3 Law: a release is in force from its effective date until the next release's. DATA.md §2.3 gives the two
    # rows: icd10cm-fy2026 from 2025-10-01, icd10cm-fy2027 from 2026-10-01.
    assert registry.release_for("2025-10-01").id == "icd10cm-fy2026"
    assert registry.release_for("2026-09-30").id == "icd10cm-fy2026"
    assert registry.release_for("2026-10-01").id == "icd10cm-fy2027"
    # COD-3 Law: a DOS before the first release's effective date has no release (R-3, and ONTOLOGY COD-3 Law).
    assert registry.release_for("2025-09-30") is None
    # R-3: the code is refused with COD-3 because E119 is billable in FY2026 (fy2026.tsv:4294), not because of the date.
    assert validate_dx("E119", "2025-09-30", registry) == "COD-3"

    # DATA.md:151-169 (ruling 7.5 as amended by R-36): a third release row needs no code change. A temporary
    # releases.json holds a third row, effective 2027-10-01, id icd10cm-fy2028, whose file is a copy of fy2027.tsv.
    # The id must match the contract pattern ^icd10cm-fy[0-9]{4}$ (R-36), so the row is named icd10cm-fy2028.
    reference = tmp_path / "reference"
    (reference / "icd10cm").mkdir(parents=True)
    shutil.copyfile(FY26, reference / "icd10cm" / "fy2026.tsv")
    shutil.copyfile(FY27, reference / "icd10cm" / "fy2027.tsv")
    shutil.copyfile(FY27, reference / "icd10cm" / "fy2028.tsv")
    _write_releases(
        reference,
        [
            {"id": "icd10cm-fy2026", "effective": "2025-10-01", "file": "fy2026.tsv"},
            {"id": "icd10cm-fy2027", "effective": "2026-10-01", "file": "fy2027.tsv"},
            {"id": "icd10cm-fy2028", "effective": "2027-10-01", "file": "fy2028.tsv"},
        ],
    )
    three = load_registry(reference)
    # R-36: the third row is returned for its effective date with no source change.
    assert three.release_for("2027-10-01").id == "icd10cm-fy2028"
    # R-36: the day before the third row's effective date is still the FY2027 release.
    assert three.release_for("2027-09-30").id == "icd10cm-fy2027"


def test_cod3_result_is_independent_of_claim_order() -> None:
    load_registry = _entry("claims_coding.codeset", "load_registry")
    validate_dx = _entry("claims_coding.validate", "validate_dx")
    # The four claims are the COD-3 Yes and No examples. Expected result, from those examples and R-3:
    #   M722 on 2026-09-30: accepted (COD-3 Yes), so None.
    #   M722 on 2026-10-01: refused with COD-3 (COD-3 No, R-3).
    #   M7221 on 2026-09-30: refused with COD-3 (COD-3 No, R-3).
    #   M7221 on 2026-10-01: accepted (COD-3 Yes), so None.
    claims = [
        ("M722", "2026-09-30"),
        ("M722", "2026-10-01"),
        ("M7221", "2026-09-30"),
        ("M7221", "2026-10-01"),
    ]
    expected: dict[tuple[str, str], str | None] = {
        ("M722", "2026-09-30"): None,
        ("M722", "2026-10-01"): "COD-3",
        ("M7221", "2026-09-30"): "COD-3",
        ("M7221", "2026-10-01"): None,
    }

    # One registry instance, forward order: the first M722 fills any cache before the second M722 is checked.
    warm = load_registry(DATA)
    forward = {c: validate_dx(c[0], c[1], warm) for c in claims}
    assert forward == expected
    # The same instance, reverse order: a cache keyed by code alone would now answer M722 on 2026-10-01 as valid.
    reverse = {c: validate_dx(c[0], c[1], warm) for c in reversed(claims)}
    assert reverse == expected
    # A cold instance, reverse order.
    cold = load_registry(DATA)
    cold_reverse = {c: validate_dx(c[0], c[1], cold) for c in reversed(claims)}
    assert cold_reverse == expected


# --- COD-4 -----------------------------------------------------------------------------------------------------------


def test_cod4_principal_and_duplicates() -> None:
    sequence_law = _entry("claims_coding.sequencing", "sequence_law")
    # COD-4 Yes: [S52501A, W010XXA] is accepted (first code is an injury code, no repeat).
    assert sequence_law(["S52501A", "W010XXA"]) is None
    # COD-4 No: [W010XXA, S52501A] is rejected with COD-4 (first-listed code is external cause, letter W).
    assert sequence_law(["W010XXA", "S52501A"]) == "COD-4"
    # COD-4 No: [E119, I10, E119] is rejected with COD-4 (a code appears twice on one claim).
    assert sequence_law(["E119", "I10", "E119"]) == "COD-4"
    # COD-4 Law: the first letter V, W, X or Y is external cause. One code per letter, each billable in fy2027.tsv
    # (V9100XA, X000XXA and Y92009 carry flag 1 there).
    assert sequence_law(["V9100XA", "E119"]) == "COD-4"
    assert sequence_law(["X000XXA", "E119"]) == "COD-4"
    assert sequence_law(["Y92009", "E119"]) == "COD-4"


# --- COD-5 -----------------------------------------------------------------------------------------------------------


def test_cod5_age_boundaries_and_leap_day() -> None:
    age_on = _entry("claims_coding.age", "age_on")
    age_law = _entry("claims_coding.age", "age_law")

    # COD-5 Yes: Z00129 (pediatric list), born 2008-11-20, DOS 2026-11-19: age 17, accepted.
    assert age_on("2008-11-20", "2026-11-19") == 17
    assert age_law("Z00129", "2008-11-20", "2026-11-19", AGE_EDITS) is None
    # COD-5 Yes: F0390 (adult list), age 15, accepted (the inclusive lower bound of 15 to 124). Hand-built dates.
    assert age_law("F0390", "2011-01-01", "2026-01-01", AGE_EDITS) is None
    # COD-5 No: Z00129, born 2008-11-20, DOS 2026-11-20: age 18, rejected with COD-5 (pediatric range is 0 to 17).
    assert age_on("2008-11-20", "2026-11-20") == 18
    assert age_law("Z00129", "2008-11-20", "2026-11-20", AGE_EDITS) == "COD-5"
    # COD-5 No: Z3800 (newborn list), age 1, rejected with COD-5 (newborn range is 0 only). Hand-built dates.
    assert age_law("Z3800", "2025-06-01", "2026-06-01", AGE_EDITS) == "COD-5"

    # Inclusive edges from the ranges in the law: pediatric 0 accepted; maternity 9 and 64 accepted, 65 refused.
    # Data: O0900 is in the maternity list (age_edits.tsv:269); DATA.md:134 names O0900 at 65 as a refusal.
    assert age_law("Z00129", "2026-01-01", "2026-06-01", AGE_EDITS) is None  # age 0
    assert age_law("O0900", "2017-01-01", "2026-01-01", AGE_EDITS) is None  # age 9
    assert age_law("O0900", "1962-01-01", "2026-01-01", AGE_EDITS) is None  # age 64
    assert age_law("O0900", "1961-01-01", "2026-01-01", AGE_EDITS) == "COD-5"  # age 65

    # COD-5 Law, plan rule: a 29 February birthday counts on 1 March in a common year.
    # Born 2008-02-29. In 2026 (common year), DOS 2026-02-28 is age 17 and DOS 2026-03-01 is age 18.
    assert age_on("2008-02-29", "2026-02-28") == 17
    assert age_on("2008-02-29", "2026-03-01") == 18
    assert age_law("Z00129", "2008-02-29", "2026-02-28", AGE_EDITS) is None
    assert age_law("Z00129", "2008-02-29", "2026-03-01", AGE_EDITS) == "COD-5"
    # Leap year 2028: the birthday is 29 February itself. DOS 2028-02-28 is age 19; DOS 2028-02-29 is age 20.
    assert age_on("2008-02-29", "2028-02-28") == 19
    assert age_on("2008-02-29", "2028-02-29") == 20

    # A code in no age list has no age edit (I10 has no row in age_edits.tsv).
    assert age_law("I10", "1950-07-07", "2026-11-06", AGE_EDITS) is None


# --- CLI smoke -------------------------------------------------------------------------------------------------------


def test_cli_smoke_runs_on_fixture_slice(tmp_path: Path) -> None:
    """The claims-coding CLI runs on its fixture slice, exits 0, and writes exactly the golden coded records.

    The slice is contracts/examples/claim.01.json and claim.02.json (WAVE2-RULINGS.md R-5). The oracle is
    coded-claim.01.json followed by coded-claim.02.json, each already ending in a line feed (R-39). Both claims are
    accepted, so the rejects file must be absent or empty (R-35: refusals go only to --rejects, never to stdout).
    """
    exe = Path(sys.executable).parent / "claims-coding"
    assert exe.exists(), (
        "claims-coding console script is not installed (parts/coding has no CLI yet)"
    )
    lines = [
        (EXAMPLES / name).read_text(encoding="utf-8").strip()
        for name in ("claim.01.json", "claim.02.json")
    ]
    rejects = tmp_path / "rejects.jsonl"
    proc = subprocess.run(
        [
            str(exe),
            "--reference",
            str(DATA),
            "--rejects",
            str(rejects),
        ],
        input="\n".join(lines) + "\n",
        capture_output=True,
        text=True,
        cwd=REPO,
        check=False,
    )
    assert proc.returncode == 0, (
        f"claims-coding exited {proc.returncode}: {proc.stderr.strip()[:300]}"
    )
    # R-5 oracle: stdout is exactly the two golden coded-claim records, in order.
    golden = "".join(
        (EXAMPLES / name).read_text(encoding="utf-8")
        for name in ("coded-claim.01.json", "coded-claim.02.json")
    )
    assert proc.stdout == golden
    # R-5 and R-35: nothing was refused, so the rejects file is absent or empty.
    assert not rejects.exists() or rejects.read_text(encoding="utf-8") == ""


# --- Follow-up: DOS for the release, COD-4 by seq, pre-release COD-2, malformed code -----------------------------------


def _example_claim() -> dict[str, Any]:
    """contracts/examples/claim.01.json as a dict: a valid intake-output claim, DOS 2026-11-11 (FY2027)."""
    loaded: dict[str, Any] = json.loads(
        (EXAMPLES / "claim.01.json").read_text(encoding="utf-8")
    )
    return loaded


def test_cod3_release_follows_line_dos_not_received_date() -> None:
    code_claim = _entry("claims_coding.cli", "code_claim")
    registry = _entry("claims_coding.codeset", "load_registry")(DATA)
    claim = _example_claim()
    claim["diagnoses"] = [{"raw": "m722", "seq": 1}]
    claim["lines"][0]["dos"] = "2026-09-30"  # FY2026 date
    claim["received_date"] = "2026-10-05"  # FY2027 date
    # The earliest line DOS governs coding (ONTOLOGY COD preamble: "a claim's date of service for coding is its
    # earliest line DOS"; G-1: "every reference lookup ... is keyed by the line's date of service"; WAVE2-RULINGS R-35).
    # M722 is billable in FY2026 (COD-3 Yes), so the claim is accepted under icd10cm-fy2026. Keyed by received_date,
    # it would be FY2027, where M722 is a header, and the claim would be refused.
    dumped = code_claim(claim, registry, AGE_EDITS).model_dump(mode="json")
    assert "coding" in dumped, f"refused with {dumped.get('law')}, expected accepted"
    assert dumped["coding"]["release_id"] == "icd10cm-fy2026"


def test_cod4_principal_is_first_listed_by_seq_not_input_order() -> None:
    code_claim = _entry("claims_coding.cli", "code_claim")
    registry = _entry("claims_coding.codeset", "load_registry")(DATA)
    claim = _example_claim()
    # Input lists seq 2 before seq 1. The principal is seq 1, S52501A (COD-4 Yes: [S52501A, W010XXA] accepted).
    claim["diagnoses"] = [{"raw": "w010xxa", "seq": 2}, {"raw": "s52501a", "seq": 1}]
    dumped = code_claim(claim, registry, AGE_EDITS).model_dump(mode="json")
    assert "coding" in dumped, f"refused with {dumped.get('law')}, expected accepted"
    assert dumped["coding"]["diagnoses"][0] == {"seq": 1, "code": "S52501A"}


def test_cod2_pre_release_codes_are_refused_by_the_billable_rule() -> None:
    validate_dx = _entry("claims_coding.validate", "validate_dx")
    registry = _entry("claims_coding.codeset", "load_registry")(DATA)
    # E119 is billable in FY2026 (fy2026.tsv:4294), so a DOS before the first release is COD-3 (ONTOLOGY COD-3 Law:
    # "A DOS before the first release's effective date ... is refused with COD-3"; WAVE2-RULINGS R-3). Both readings
    # below agree on this one.
    assert validate_dx("E119", "2025-09-30", registry) == "COD-3"
    # S72001 is billable in no release. WAVE2-RULINGS R-3 says "S72001 ... COD-2 on any date", but the same ruling
    # and ONTOLOGY COD-3 say a pre-release DOS is COD-3. Those readings conflict (ASK 6), so only refusal is asserted.
    assert validate_dx("S72001", "2025-09-30", registry) is not None


def test_malformed_code_is_refused_and_later_claims_are_still_coded(
    tmp_path: Path, capsys: Any
) -> None:
    run = _entry("claims_coding.cli", "run")
    registry = _entry("claims_coding.codeset", "load_registry")(DATA)
    # An 8-character diagnosis (S72001AB) is in no table. COD-2: "a diagnosis code is valid only if the release table
    # has it with billable = 1", so it is refused with a reject record (G-6: "A refused claim is written only to the
    # rejects file"; records in = records out + rejects). Coding carries on: the next claim is still coded, and the
    # run exits 0 (WAVE2-RULINGS R-1: exit 1 is for an input line that is not a record of the input shape; an
    # 8-character string is a valid input shape, as claim-input.schema.json allows any non-empty string).
    bad = _example_claim()
    bad["claim_id"] = "CLM-2026-000901"
    bad["diagnoses"] = [{"raw": "s72001ab", "seq": 1}]
    good = _example_claim()  # CLM-2026-000171, accepted
    rejects_path = tmp_path / "rejects.jsonl"
    with rejects_path.open("w", encoding="utf-8") as rejects:
        status = run([json.dumps(bad), json.dumps(good)], registry, AGE_EDITS, rejects)
    assert status == 0, f"run exited {status} instead of carrying on"
    out_lines = capsys.readouterr().out.splitlines()
    coded = [json.loads(line) for line in out_lines]
    # The valid claim is coded and written to stdout.
    assert [c.get("claim_id") for c in coded] == ["CLM-2026-000171"]
    # The malformed claim is one reject record with the claim ID and a law and reason (G-6). The law ID is ASK 7.
    rejected = [json.loads(line) for line in rejects_path.read_text().splitlines()]
    assert [r.get("claim_id") for r in rejected] == ["CLM-2026-000901"]
    assert rejected[0].get("law") is not None
    assert rejected[0].get("reason") is not None
