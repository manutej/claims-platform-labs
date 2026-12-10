"""Acceptance tests for intake: INT-1, INT-2, INT-3 (spec/ONTOLOGY.md, section INT).

Written from the law statements and their Yes and No examples, plus the data tables the examples name (reason codes,
procedure dates). Black box: each test runs the intake CLI (spec/ARCHITECTURE.md §4) on hand-written FHIR-shaped inputs
(contracts/claim-input.schema.json) and reads the claim records it writes to stdout and the rejects it writes to
--rejects (contracts/reject.schema.json). Nothing here imports product code.

Entry points the spec does not name (the green cell must provide them; a missing one is an assertion failure):
  console script `claims-intake` in the workspace venv, with --profile {fictional,production} and --rejects PATH;
  it exits 0 when it refuses claims (refusals go to the rejects file, G-6).

Identifiers in this file: no real-valid NPI is written as a literal (DATA.md §8 item 4). ONTOLOGY INT-1's wrong-digit
No example is real-valid, so it is replaced by a value that fails both checks (see the INT-1 test); the real-valid CMS
example is computed at test time from its stem (DATA.md §5).
"""

from __future__ import annotations

import json
import subprocess
import sys
import tempfile
from collections.abc import Iterable
from dataclasses import dataclass
from pathlib import Path
from typing import Any, cast

import jsonschema  # type: ignore[import-untyped]  # no types-jsonschema in the lock; adding it is a build change

REPO = Path(__file__).resolve().parent.parent
INPUT_SCHEMA = REPO / "contracts" / "claim-input.schema.json"
CLAIM_SCHEMA = REPO / "contracts" / "claim.schema.json"
REJECT_SCHEMA = REPO / "contracts" / "reject.schema.json"
REFERENCE = REPO / "data"  # WAVE2-RULINGS R-1, R-7: intake reads its tables from --reference DIR
CLI = Path(sys.executable).with_name("claims-intake")

MEMBER = "ZZM000000042"  # ARCHITECTURE.md §3 internal-record example (fictional)
BILLING = "1900000010"  # ONTOLOGY INT-1 Yes (profile fictional accepted)
RENDERING = "1900000028"  # DATA.md §5 worked value (fictional check passes)
DOS = "2026-10-14"  # ARCHITECTURE.md §3 example line
REASON_INT1 = "INTK-001"  # data/plan/reason_codes.csv line 2 (INT-1)
REASON_INT2 = "INTK-002"  # data/plan/reason_codes.csv line 3 (INT-2)
REASON_INT3 = "INTK-003"  # data/plan/reason_codes.csv line 4 (INT-3)


def _npi_digit(stem: str, constant: int) -> int:
    # DATA.md §5: Luhn over the nine-digit stem, doubling from its rightmost digit, plus a constant.
    # Real NPI constant 24; the lab's fictional profile uses 27.
    total = 0
    for index, char in enumerate(reversed(stem)):
        digit = int(char)
        if index % 2 == 0:
            digit *= 2
            if digit > 9:
                digit -= 9
        total += digit
    return (10 - (total + constant) % 10) % 10


def _npi(stem: str, constant: int) -> str:
    return stem + str(_npi_digit(stem, constant))


@dataclass(frozen=True)
class Run:
    accepted: dict[str, dict[str, Any]]
    rejected: dict[str, dict[str, Any]]


def _line(
    sequence: int,
    code: str,
    *,
    dos: str = DOS,
    amount: str = "185.00",
    modifier: str | None = None,
    units: int = 1,
) -> dict[str, Any]:
    line: dict[str, Any] = {
        "sequence": sequence,
        "servicedDate": dos,
        "productOrService": {"coding": [{"code": code}]},
        "quantity": {"value": units},
        "net": {"value": amount},
        "locationCodeableConcept": {"coding": [{"code": "11"}]},
    }
    if modifier is not None:
        line["modifier"] = [{"coding": [{"code": modifier}]}]
    return line


def _claim(
    claim_id: str,
    *,
    billing: str = BILLING,
    rendering: str = RENDERING,
    lines: list[dict[str, Any]] | None = None,
) -> dict[str, Any]:
    # Base claim: ARCHITECTURE.md §3 internal-record example, written as its FHIR input (FHIR-MAPPING.md rows 1-16).
    return {
        "resourceType": "Claim",
        "id": claim_id,
        "created": "2026-11-03",
        "contained": [{"resourceType": "Patient", "identifier": [{"value": MEMBER}], "birthDate": "2007-12-20"}],
        "provider": {"identifier": {"value": billing}},
        "careTeam": [{"provider": {"identifier": {"value": rendering}}}],
        "diagnosis": [{"sequence": 1, "diagnosisCodeableConcept": {"coding": [{"code": "S72.001A"}]}}],
        "item": lines if lines is not None else [_line(1, "ZZ120", modifier="RT")],
    }


def _run(tmp_path: Path, claims: list[dict[str, Any]], profile: str = "fictional") -> Run:
    validator = jsonschema.Draft202012Validator(_schema(INPUT_SCHEMA))
    for claim in claims:
        errors = [error.message for error in validator.iter_errors(claim)]
        assert not errors, f"test input {claim['id']} is not a valid claim-input: {errors}"
    assert CLI.exists(), f"{CLI.name} is not installed in the workspace venv yet (no console script in parts/intake)"

    run_dir = Path(tempfile.mkdtemp(dir=tmp_path))
    rejects_path = run_dir / "rejects.jsonl"
    stdin_text = "".join(json.dumps(claim, sort_keys=True, separators=(",", ":")) + "\n" for claim in claims)
    proc = subprocess.run(
        [str(CLI), "--profile", profile, "--reference", str(REFERENCE), "--rejects", str(rejects_path)],
        input=stdin_text,
        capture_output=True,
        text=True,
        check=False,
    )
    assert proc.returncode == 0, f"{CLI.name} exited {proc.returncode}: {proc.stderr.strip()}"

    rejects_text = rejects_path.read_text(encoding="utf-8") if rejects_path.exists() else ""
    accepted = {rec["claim_id"]: rec for rec in _jsonl(proc.stdout)}
    rejected = {rec["claim_id"]: rec for rec in _jsonl(rejects_text)}
    # G-6: records in = records out + rejects, and nothing is dropped.
    assert len(accepted) + len(rejected) == len(claims), (
        f"G-6: {len(claims)} in, {len(accepted)} out, {len(rejected)} rejected"
    )
    # CON-1: every record the stage writes validates against its schema (WAVE2-RULINGS R-37).
    _assert_valid(accepted.values(), CLAIM_SCHEMA)
    _assert_valid(rejected.values(), REJECT_SCHEMA)
    return Run(accepted=accepted, rejected=rejected)


def _schema(path: Path) -> dict[str, Any]:
    return cast(dict[str, Any], json.loads(path.read_text(encoding="utf-8")))


def _assert_valid(records: Iterable[dict[str, Any]], schema_path: Path) -> None:
    validator = jsonschema.Draft202012Validator(_schema(schema_path))
    for record in records:
        errors = [error.message for error in validator.iter_errors(record)]
        assert not errors, f"{record.get('claim_id')} does not validate against {schema_path.name}: {errors}"


def _jsonl(text: str) -> list[dict[str, Any]]:
    return [json.loads(line) for line in text.splitlines() if line.strip()]


def _assert_refused(run: Run, claim_id: str, law: str, reason: str) -> None:
    record = run.rejected.get(claim_id)
    assert record is not None, (
        f"{claim_id} was not refused; accepted {sorted(run.accepted)}, rejected {sorted(run.rejected)}"
    )
    # G-6: every refusal names its law and one reason code from data/plan/reason_codes.csv.
    assert (record["stage"], record["law"], record["reason"]) == ("intake", law, reason), record


def _assert_accepted(run: Run, claim_id: str) -> dict[str, Any]:
    record = run.accepted.get(claim_id)
    assert record is not None, f"{claim_id} was not accepted; rejected {run.rejected.get(claim_id)}"
    return record


def test_int1_check_digit_is_enforced(tmp_path: Path) -> None:
    # INT-1 Yes, profile fictional: "1900000010" accepted.
    run = _run(tmp_path, [_claim("CLM-2026-000131", billing=BILLING)])
    assert _assert_accepted(run, "CLM-2026-000131")["billing_npi"] == "1900000010"

    # INT-1 Yes, profile production: the CMS documented example (DATA.md §5) is accepted. It is computed from its stem
    # at test time so the literal never ships (G-3). The same value is used as rendering NPI, so only billing is tested.
    cms_npi = _npi("123456789", 24)
    run = _run(tmp_path, [_claim("CLM-2026-000132", billing=cms_npi, rendering=cms_npi)], profile="production")
    assert _assert_accepted(run, "CLM-2026-000132")["billing_npi"] == cms_npi

    # INT-1 No, profile fictional: wrong check digit. 1900000020 fails the fictional check (needs 8) and the real
    # check (needs 1), so it is refused on the digit alone. (ONTOLOGY's real-valid No example is not used.)
    run = _run(tmp_path, [_claim("CLM-2026-000133", billing="1900000020")])
    _assert_refused(run, "CLM-2026-000133", "INT-1", REASON_INT1)

    # INT-1 No, profile fictional: leading 3. 3900000016 has a fictional-valid digit (stem 390000001 gives 6 under the
    # DATA.md §5 constants), so only the leading-digit rule refuses it.
    run = _run(tmp_path, [_claim("CLM-2026-000134", billing="3900000016")])
    _assert_refused(run, "CLM-2026-000134", "INT-1", REASON_INT1)

    # INT-1 No, profile fictional: nine digits. 190000001 is the stem of 1900000010 with no check digit.
    run = _run(tmp_path, [_claim("CLM-2026-000135", billing="190000001")])
    _assert_refused(run, "CLM-2026-000135", "INT-1", REASON_INT1)

    # Derived from the law's statement: profile production uses 24, so 1900000010 (real digit 3) is refused there.
    run = _run(tmp_path, [_claim("CLM-2026-000136", billing=BILLING, rendering=cms_npi)], profile="production")
    _assert_refused(run, "CLM-2026-000136", "INT-1", REASON_INT1)

    # Derived from the law's statement: profile fictional uses 27, so the CMS value (real digit 3, fictional digit 0)
    # is refused there. This is the INT-1 case where the real check passes and the lab's check must still refuse it.
    run = _run(tmp_path, [_claim("CLM-2026-000137", billing=cms_npi)])
    _assert_refused(run, "CLM-2026-000137", "INT-1", REASON_INT1)

    # WAVE2-RULINGS R-10: INT-1 checks the rendering NPI as well as the billing NPI. The billing value is valid, the
    # rendering value 1900000020 is not.
    run = _run(tmp_path, [_claim("CLM-2026-000138", billing=BILLING, rendering="1900000020")])
    _assert_refused(run, "CLM-2026-000138", "INT-1", REASON_INT1)


def test_int2_duplicate_key_includes_modifier_and_provider(tmp_path: Path) -> None:
    base = [_line(1, "ZZ120", modifier="RT")]
    claims = [
        # C: identical to A in every key field. Fed first, so the duplicate pair arrives in reverse claim-ID order.
        # INT-2 No: "rejected with INT-2".
        _claim("CLM-2026-000143", lines=[_line(1, "ZZ120", modifier="RT")]),
        # A: the lower claim ID of the duplicate pair; fed second.
        _claim("CLM-2026-000141", lines=base),
        # B: same member, provider and day; modifier LT. INT-2 Yes: "ZZ120 with modifier RT and ZZ120 with LT ...
        # both accepted".
        _claim("CLM-2026-000142", lines=[_line(1, "ZZ120", modifier="LT")]),
        # D: identical to A except the rendering NPI. The key includes the rendering NPI (INT-2 Law), so accepted.
        # 1900000036 is a DATA.md §5 worked value that passes the fictional check.
        _claim("CLM-2026-000144", rendering="1900000036", lines=[_line(1, "ZZ120", modifier="RT")]),
        # E: line 1 matches A's key, line 2 does not. INT-2 Law: refused "only when every one of its lines matches".
        _claim("CLM-2026-000145", lines=[_line(1, "ZZ120", modifier="RT"), _line(2, "ZZ121", amount="106.02")]),
    ]
    run = _run(tmp_path, claims)

    # W3-1 (spec/WAVE3-RULINGS.md): "INT-2 keeps the claim with the lowest claim ID among duplicates; the others are
    # rejected. The result no longer depends on input order". Expected value changed: 141 is the lower ID and is
    # kept even though 143 was fed first. Red on the current first-in-input-order code.
    _assert_accepted(run, "CLM-2026-000141")
    _assert_accepted(run, "CLM-2026-000142")
    # W3-1 (spec/WAVE3-RULINGS.md): the higher ID of the duplicate pair is rejected with INT-2, whatever the input
    # order. Expected value changed by ruling: 143 is refused because its ID is higher than 141's.
    _assert_refused(run, "CLM-2026-000143", "INT-2", REASON_INT2)
    _assert_accepted(run, "CLM-2026-000144")
    _assert_accepted(run, "CLM-2026-000145")


def test_int3_amounts_exact_and_codes_from_table(tmp_path: Path) -> None:
    claims = [
        # Yes: "185.00" becomes 18500; G0008 accepted (data/hcpcs/hcpcs2027-jan.tsv:2238, added 1994-01-01).
        _claim("CLM-2026-000151", lines=[_line(1, "ZZ120", amount="185.00")]),
        _claim("CLM-2026-000152", lines=[_line(1, "G0008", amount="185.5")]),  # "exactly", one decimal: 18550
        # No: "185.005" has three decimals.
        _claim("CLM-2026-000153", lines=[_line(1, "ZZ111", amount="185.005")]),
        # No: Z9999 has the Level II shape but is in neither table.
        _claim("CLM-2026-000154", lines=[_line(1, "Z9999", amount="185.00")]),
        # No: G9999X is in neither table.
        _claim("CLM-2026-000155", lines=[_line(1, "G9999X", amount="185.00")]),
        # No: C5271 on 2026-01-15, after its termination on 2025-12-31 (hcpcs2027-jan.tsv:1095).
        _claim("CLM-2026-000156", lines=[_line(1, "C5271", dos="2026-01-15", amount="185.00")]),
        # Derived from "not after terminated": C5271 on its termination date 2025-12-31 is accepted.
        _claim("CLM-2026-000157", lines=[_line(1, "C5271", dos="2025-12-31", amount="185.00")]),
        # Derived from "on or after added": C5271 before its added date 2014-01-01 is refused.
        _claim("CLM-2026-000158", lines=[_line(1, "C5271", dos="2013-12-31", amount="185.00")]),
        # WAVE2-RULINGS R-9: ZZ900 is active 2024-01-01 to 2026-09-30 inclusive (procedures_fictional.csv:42).
        _claim("CLM-2026-000159", lines=[_line(1, "ZZ900", dos="2026-09-30", amount="185.00")]),
        _claim("CLM-2026-000160", lines=[_line(1, "ZZ900", dos="2026-10-01", amount="185.00")]),
        _claim("CLM-2026-000161", lines=[_line(1, "ZZ900", dos="2023-12-31", amount="185.00")]),
    ]
    run = _run(tmp_path, claims)

    assert _assert_accepted(run, "CLM-2026-000151")["lines"][0]["billed_cents"] == 18500
    assert _assert_accepted(run, "CLM-2026-000152")["lines"][0]["billed_cents"] == 18550
    _assert_refused(run, "CLM-2026-000153", "INT-3", REASON_INT3)
    _assert_refused(run, "CLM-2026-000154", "INT-3", REASON_INT3)
    _assert_refused(run, "CLM-2026-000155", "INT-3", REASON_INT3)
    _assert_refused(run, "CLM-2026-000156", "INT-3", REASON_INT3)
    _assert_accepted(run, "CLM-2026-000157")
    _assert_refused(run, "CLM-2026-000158", "INT-3", REASON_INT3)
    _assert_accepted(run, "CLM-2026-000159")
    _assert_refused(run, "CLM-2026-000160", "INT-3", REASON_INT3)
    _assert_refused(run, "CLM-2026-000161", "INT-3", REASON_INT3)
    # WAVE2-RULINGS R-37: intake writes every diagnosis seq of the claim on every line; the base claim has one.
    assert _assert_accepted(run, "CLM-2026-000151")["lines"][0]["dx"] == [1]


def _raw_run(
    tmp_path: Path, text: str
) -> tuple[subprocess.CompletedProcess[str], dict[str, dict[str, Any]], dict[str, dict[str, Any]]]:
    """Run the CLI on exact stdin text, without the input-schema check, and return its exit and both outputs."""
    assert CLI.exists(), f"{CLI.name} is not installed in the workspace venv yet (no console script in parts/intake)"
    rejects_path = Path(tempfile.mkdtemp(dir=tmp_path)) / "rejects.jsonl"
    proc = subprocess.run(
        [str(CLI), "--profile", "fictional", "--reference", str(REFERENCE), "--rejects", str(rejects_path)],
        input=text,
        capture_output=True,
        text=True,
        check=False,
    )
    rejects_text = rejects_path.read_text(encoding="utf-8") if rejects_path.exists() else ""
    accepted = {rec["claim_id"]: rec for rec in _jsonl(proc.stdout)}
    rejected = {rec["claim_id"]: rec for rec in _jsonl(rejects_text)}
    return proc, accepted, rejected


def test_int3_start_date_is_inclusive(tmp_path: Path) -> None:
    # WAVE2-RULINGS R-9 and INT-3 Law: active when start <= DOS, both ends inclusive. ZZ120 starts 2025-10-01
    # (data/plan/procedures_fictional.csv:10). DOS equal to the start is accepted; the day before is not.
    run = _run(
        tmp_path,
        [
            _claim("CLM-2026-000181", lines=[_line(1, "ZZ120", dos="2025-10-01", amount="185.00")]),
            _claim("CLM-2026-000182", lines=[_line(1, "ZZ120", dos="2025-09-30", amount="185.00")]),
        ],
    )
    _assert_accepted(run, "CLM-2026-000181")
    _assert_refused(run, "CLM-2026-000182", "INT-3", REASON_INT3)


def test_int3_amount_text_with_trailing_newline_is_not_accepted(tmp_path: Path) -> None:
    # INT-3 Law: "a billed amount arrives as decimal text with at most two decimals". "185.00" plus a newline is not
    # decimal text, and the input shape (claim-input.schema.json, net.value pattern ^[0-9]+(\.[0-9]+)?$) does not match
    # it either. ASK (see RED-RUN.md, Verifier follow-up): the law does not say whether such a line is an input-shape
    # error (exit 1, R-1) or an INT-3 refusal. Both are asserted as acceptable; accepting it as 18500 is not.
    claim = _claim("CLM-2026-000183", lines=[_line(1, "ZZ120", amount="185.00")])
    claim["item"][0]["net"]["value"] = "185.00\n"
    proc, accepted, rejected = _raw_run(tmp_path, json.dumps(claim, sort_keys=True) + "\n")
    accepted_record = accepted.get("CLM-2026-000183")
    assert accepted_record is None, f"'185.00' plus a newline was accepted: {accepted_record}"
    if proc.returncode == 0:
        record = rejected.get("CLM-2026-000183")
        assert record is not None and (record["law"], record["reason"]) == ("INT-3", REASON_INT3), record
    else:
        assert proc.returncode == 1, f"unexpected exit {proc.returncode}: {proc.stderr.strip()}"


def test_zero_line_claim_is_an_input_shape_error_not_a_duplicate(tmp_path: Path) -> None:
    # claim-input.schema.json: "item" has minItems 1, so a claim with no lines is not a record of the input shape.
    # WAVE2-RULINGS R-1: an input line that is not a record of the stage's input shape exits 1 and names its line.
    # No law ID covers a shape error, so the test asserts only that the claim is not refused as a duplicate (INT-2),
    # which is what `all([])` produces today. ASK (see RED-RUN.md, Verifier follow-up): which law or exit applies.
    claim = _claim("CLM-2026-000184", lines=[])
    proc, accepted, rejected = _raw_run(tmp_path, json.dumps(claim, sort_keys=True) + "\n")
    assert proc.returncode == 1, f"R-1: a zero-line claim must exit 1 (input shape), got {proc.returncode}"
    assert "CLM-2026-000184" not in accepted, "a zero-line claim must not be written as a claim"
    assert rejected.get("CLM-2026-000184", {}).get("law") != "INT-2", "a zero-line claim is not a duplicate (INT-2)"
