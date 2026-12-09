"""Acceptance tests for the audit part: AUD-1 and AUD-2 (spec/ONTOLOGY.md).

Written from the laws' statements and Yes/No examples, plus hand-written adjudicated records built from the same
examples and from data/plan/ (ptp_pairs.csv, fee_schedule.csv, unit_limits.csv, reason_codes.csv). Each expected value
carries its source in a comment.

Entry point the spec does not name: the `claims-audit` console script (ARCHITECTURE.md §4). It reads adjudicated-claim
JSONL on stdin and writes audited-claim JSONL on stdout, one output record per input record; findings go in each
record's audit.findings (CON-3). The script is looked up in the interpreter's bin directory, and a missing one is an
assertion failure, not an import error.

ASK (AUD-1 "column-two lines", DATA.md §7.11 item 3; see parts/audit/RED-RUN.md). The law text does not define
"column-two line", and no contract field carries pair membership. Three readings are open: (A) any code that is column
two of any pair, partner present or not (DATA.md §7.8); (B) a column-two line whose column-one partner is in the batch;
(C) a line denied as a column-two edit (EDT-1 or EDT-2). The fixture below puts every column-two line in a claim with
its column-one partner, under the pair ZZ120,ZZ121 (indicator 0), with the column-two line denied. On that fixture all
three readings pick the same lines, so the assertions here hold on each. The 80 percent denominator and the 5-claim
threshold boundary are not asserted: the fixture's counts (6 of 6, 1 of 6) do not depend on either.
"""

from __future__ import annotations

import copy
import json
import subprocess
import sys
from pathlib import Path
from typing import Any, cast

import jsonschema  # type: ignore[import-untyped]  # no types-jsonschema in the lock; adding it is a build change

REPO = Path(__file__).resolve().parent.parent
CONTRACTS = REPO / "contracts"
AUDIT_SRC = REPO / "parts" / "audit" / "src" / "claims_audit"
AUDIT_CLI = "claims-audit"

# providers.jsonl audit pair (DATA.md §3, §5): 1900000028 is the seeded provider, 1900000036 its twin (ONTOLOGY AUD-1).
SEEDED_NPI = "1900000028"
TWIN_NPI = "1900000036"
UNITS_NPI = "1900000028"

MEMBER_ID = "ZZM000000010"  # shape ZZM + 9 digits (contracts/adjudicated-claim.schema.json member pattern)
DOB = "1950-07-07"  # contracts/examples/adjudicated-claim.02.json
RELEASE = "icd10cm-fy2027"  # contracts/examples/adjudicated-claim.02.json (DOS 2026-11-06 is in FY2027, ONTOLOGY COD-3)
DOS = "2026-11-06"  # contracts/examples/adjudicated-claim.02.json
RECEIVED = "2026-11-21"  # contracts/examples/adjudicated-claim.02.json
COLUMN_ONE_FEE = 18500  # data/plan/fee_schedule.csv:67 (ZZ120, nonfacility, 2025-10-01)
COLUMN_TWO_FEE = 20400  # data/plan/fee_schedule.csv:69 (ZZ121, nonfacility, 2025-10-01)
ZZ310_FEE = 18600  # data/plan/fee_schedule.csv:111 (ZZ310, nonfacility, 2025-10-01); billed = fee * units
ZZ310_UNITS = 4  # 3 claims x 4 units = 12 summed over the member, code and DOS; limit 6 (unit_limits.csv:21)


def _schema(name: str) -> dict[str, Any]:
    return cast(
        dict[str, Any],
        json.loads((CONTRACTS / f"{name}.schema.json").read_text(encoding="utf-8")),
    )


def _errors(schema: dict[str, Any], record: Any) -> list[str]:
    validator = jsonschema.Draft202012Validator(schema)
    return [error.message for error in validator.iter_errors(record)]


def _canonical(value: Any) -> str:
    # G-5 Law: "JSON is written canonically (UTF-8, keys sorted, no insignificant spaces, one record per line)".
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False)


def _line(
    number: int, procedure: str, modifiers: list[str], units: int, billed_cents: int
) -> dict[str, Any]:
    return {
        "line": number,
        "dos": DOS,
        "pos": "11",  # POS 11 is nonfacility (data/plan/pos_rate_class.csv)
        "procedure": procedure,
        "modifiers": modifiers,
        "units": units,
        "billed_cents": billed_cents,
        "dx": [1],
    }


def _header(claim_id: str, npi: str) -> dict[str, Any]:
    return {
        "schema_version": "1.0",
        "claim_id": claim_id,
        "received_date": RECEIVED,
        "member": {"member_id": MEMBER_ID, "dob": DOB},
        "billing_npi": npi,
        "rendering_npi": npi,
        "diagnoses": [{"seq": 1, "raw": "i10"}],
        "coding": {
            "release_id": RELEASE,
            "status": "accepted",
            "diagnoses": [{"seq": 1, "code": "I10"}],
        },
    }


def _pair_claim(claim_id: str, npi: str, modifiers: list[str]) -> dict[str, Any]:
    # Pair ZZ120 (column one) with ZZ121 (column two), effective 2025-10-01, modifier_indicator 0
    # (data/plan/ptp_pairs.csv row 1; ONTOLOGY EDT-1 Yes uses the same pair). A bypass modifier never lifts a
    # denial on indicator 0 (ONTOLOGY EDT-2 No: "still denied with EDT-2"). Without a modifier the denial is EDT-1,
    # PLAN-110 (data/plan/reason_codes.csv). With a bypass modifier it is EDT-2, PLAN-111 (DATA.md §7.3 labelling).
    law, reason = ("EDT-2", "PLAN-111") if modifiers else ("EDT-1", "PLAN-110")
    record = _header(claim_id, npi)
    record["lines"] = [
        _line(1, "ZZ120", [], 1, COLUMN_ONE_FEE),
        _line(2, "ZZ121", modifiers, 1, COLUMN_TWO_FEE),
    ]
    record["edits"] = {
        "tables_version": "plan-2026.4",  # contracts/examples/adjudicated-claim.02.json
        "lines": [
            {"line": 1, "status": "pass"},
            {"line": 2, "status": "deny", "law": law, "reason": reason},
        ],
    }
    record["adjudication"] = {
        "lines": [
            {
                "line": 1,
                "allowed_cents": COLUMN_ONE_FEE,
                "paid_cents": COLUMN_ONE_FEE,
                "adjustments": [],
            },
            {
                "line": 2,
                "allowed_cents": 0,
                "paid_cents": 0,
                "adjustments": [
                    {
                        "group": "PLAN",
                        "reason": reason,
                        "amount_cents": COLUMN_TWO_FEE,
                        "law": law,
                    }
                ],
                "denial": {"law": law, "reason": reason},
            },
        ]
    }
    return record


def _units_claim(claim_id: str, npi: str) -> dict[str, Any]:
    # ZZ310: unit limit 6, adjudication indicator 3 (data/plan/unit_limits.csv:21), so units are summed over the
    # member, code and DOS. Each of the three claims carries 4 units on the same member and DOS: 12 > 6, so every
    # line is denied EDT-3 / PLAN-112 (ONTOLOGY EDT-3 No: "all three denied with EDT-3").
    billed = ZZ310_FEE * ZZ310_UNITS
    record = _header(claim_id, npi)
    record["lines"] = [_line(1, "ZZ310", [], ZZ310_UNITS, billed)]
    record["edits"] = {
        "tables_version": "plan-2026.4",
        "lines": [{"line": 1, "status": "deny", "law": "EDT-3", "reason": "PLAN-112"}],
    }
    record["adjudication"] = {
        "lines": [
            {
                "line": 1,
                "allowed_cents": 0,
                "paid_cents": 0,
                "adjustments": [
                    {
                        "group": "PLAN",
                        "reason": "PLAN-112",
                        "amount_cents": billed,
                        "law": "EDT-3",
                    }
                ],
                "denial": {"law": "EDT-3", "reason": "PLAN-112"},
            }
        ]
    }
    return record


def _cli(law: str) -> Path:
    path = Path(sys.executable).parent / AUDIT_CLI
    assert path.is_file(), (
        f"{law}: the {AUDIT_CLI} console script does not exist yet (ARCHITECTURE.md §4)"
    )
    return path


def _run_audit(law: str, records: list[dict[str, Any]]) -> list[dict[str, Any]]:
    stdin = "".join(_canonical(record) + "\n" for record in records)
    done = subprocess.run(
        [str(_cli(law))], input=stdin.encode("utf-8"), capture_output=True, check=False
    )
    assert done.returncode == 0, (
        f"{law}: {AUDIT_CLI} exited {done.returncode}: {done.stderr.decode('utf-8', 'replace')[:300]}"
    )
    out: list[dict[str, Any]] = [
        json.loads(line)
        for line in done.stdout.decode("utf-8").splitlines()
        if line.strip()
    ]
    assert len(out) == len(records), (
        f"{law}: {len(out)} records out for {len(records)} in (one record per record)"
    )
    return out


def _findings(records: list[dict[str, Any]], rule: str) -> list[dict[str, Any]]:
    return [
        finding
        for record in records
        for finding in record.get("audit", {}).get("findings", [])
        if finding.get("rule") == rule
    ]


def _assert_valid_inputs(law: str, records: list[dict[str, Any]]) -> None:
    # The hand-written input must itself be a valid adjudicated record (CON-1); a failure here is a fixture bug.
    schema = _schema("adjudicated-claim")
    for record in records:
        errors = _errors(schema, record)
        assert not errors, (
            f"{law}: hand-written input {record['claim_id']} fails adjudicated-claim.schema.json: {errors[:3]}"
        )


def test_aud1_seeded_fires_twin_does_not() -> None:
    # AUD-1 Yes: provider 1900000028 (6 of 6 column-two lines with XS): flagged.
    # AUD-1 No: twin provider 1900000036 (same claims, 1 of 6 with XS): not flagged.
    # AUD-1 Law: the bypass-saturation rule reads contract fields only; no rule may read data/fixtures/labels.jsonl.
    seeded_ids = [f"CLM-2026-{301 + i:06d}" for i in range(6)]
    twin_ids = [f"CLM-2026-{311 + i:06d}" for i in range(6)]
    seeded = [_pair_claim(claim_id, SEEDED_NPI, ["XS"]) for claim_id in seeded_ids]
    twin = [
        _pair_claim(claim_id, TWIN_NPI, ["XS"] if i == 0 else [])
        for i, claim_id in enumerate(twin_ids)
    ]
    inputs = seeded + twin
    _assert_valid_inputs("AUD-1", inputs)

    out = _run_audit("AUD-1", inputs)
    hits = _findings(out, "bypass-saturation")
    seeded_flagged = any(
        bool(finding.get("evidence")) and set(finding["evidence"]) <= set(seeded_ids)
        for finding in hits
    )
    twin_flagged = any(
        set(finding.get("evidence", [])) & set(twin_ids) for finding in hits
    )
    assert seeded_flagged, (
        "AUD-1: provider 1900000028 (6 of 6 column-two lines with XS) is not flagged by bypass-saturation"
    )
    assert not twin_flagged, (
        "AUD-1: twin provider 1900000036 (1 of 6 column-two lines with XS) is flagged by bypass-saturation"
    )

    rules = AUDIT_SRC / "rules.py"
    assert rules.is_file(), (
        "AUD-1: claims_audit/rules.py does not exist yet (ARCHITECTURE.md §6)"
    )
    for path in sorted(AUDIT_SRC.rglob("*.py")):
        assert "labels.jsonl" not in path.read_text(encoding="utf-8"), (
            f"AUD-1: {path.name} reads data/fixtures/labels.jsonl; no rule may (ONTOLOGY AUD-1 No)"
        )


def test_aud2_findings_carry_law_and_sorted_evidence() -> None:
    # AUD-2 Law: every finding names its rule, the law it relies on, and the claim IDs that are its evidence, sorted.
    # Audit changes no amount.
    # AUD-2 Yes: {"rule": "units-ceiling", "law": "EDT-3", "evidence": ["CLM-2026-000188", "CLM-2026-000190",
    #            "CLM-2026-000197"]}
    # AUD-2 No: {"rule": "units-ceiling", "score": 0.91} (no law, no evidence: refused).
    # AUD-1 Law: units-ceiling is a provider with 3 or more EDT-3 denials for one code, so exactly three fires.
    evidence_yes = ["CLM-2026-000188", "CLM-2026-000190", "CLM-2026-000197"]
    inputs = [_units_claim(claim_id, UNITS_NPI) for claim_id in evidence_yes]
    _assert_valid_inputs("AUD-2", inputs)

    out = _run_audit("AUD-2", inputs)
    expected = {"rule": "units-ceiling", "law": "EDT-3", "evidence": evidence_yes}
    assert any(finding == expected for finding in _findings(out, "units-ceiling")), (
        "AUD-2: no units-ceiling finding {rule, law EDT-3, the three claim IDs} for provider 1900000028"
    )

    audited = _schema("audited-claim")
    inputs_by_id = {record["claim_id"]: record for record in inputs}
    for record in out:
        errors = _errors(audited, record)
        assert not errors, (
            f"AUD-2: output {record['claim_id']} fails audited-claim.schema.json: {errors[:3]}"
        )
        assert (
            record["adjudication"] == inputs_by_id[record["claim_id"]]["adjudication"]
        ), f"AUD-2: audit changed the adjudication (amounts) of {record['claim_id']}"
        for finding in record["audit"]["findings"]:
            assert set(finding) == {"rule", "law", "evidence"}, (
                f"AUD-2: finding has keys {sorted(finding)}; it is rule, law, evidence and nothing else"
            )
            evidence = finding["evidence"]
            assert evidence and evidence == sorted(evidence), (
                f"AUD-2: evidence {evidence} must be non-empty and sorted ascending"
            )

    # AUD-2 No: a finding with a score and no law or evidence must be refused by the contract.
    no_example = copy.deepcopy(out[0])
    no_example["audit"]["findings"] = [{"rule": "units-ceiling", "score": 0.91}]
    assert _errors(audited, no_example), (
        "AUD-2: {rule, score} with no law and no evidence passed audited-claim.schema.json"
    )
