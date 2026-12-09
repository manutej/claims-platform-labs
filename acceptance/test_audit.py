"""Acceptance tests for the audit part: AUD-1 and AUD-2 (spec/ONTOLOGY.md, as amended by spec/WAVE2-RULINGS.md).

Written from the laws' statements and Yes/No examples, plus hand-written adjudicated records built from the same
examples and from data/plan/. Each expected value carries its source in a comment: a law ID with its Yes/No example,
a data file:line, or a ruling (R-n).

Entry point (R-1, R-26, R-32): `claims-audit --plan data/plan` reads adjudicated-claim JSONL on stdin and writes
audited-claim JSONL on stdout, one output record per input record, in input order. Findings are written identically
on every claim in their evidence and on no other claim (R-30). The script is looked up in the interpreter's bin
directory; a missing one is an assertion failure, not an import error.

Column-two lines (R-25): a line whose procedure is in the column2 column of ptp_pairs.csv, in any row, whatever the
pair's dates and whether or not its partner was billed. Fires (R-27): B >= 5 and 100*B >= 80*N, N the claims with a
column-two line, B those with a bypass modifier on one.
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
PLAN = REPO / "data" / "plan"
AUDIT_SRC = REPO / "parts" / "audit" / "src" / "claims_audit"
AUDIT_CLI = "claims-audit"

# providers.jsonl audit pair (DATA.md §3, §5): 1900000028 is the seeded provider, 1900000036 its twin (ONTOLOGY AUD-1).
SEEDED_NPI = "1900000028"
TWIN_NPI = "1900000036"
# providers.jsonl:5 and R-25: the second seeded provider.
SECOND_SEEDED_NPI = "1900000051"

MEMBER_ID = "ZZM000000010"  # shape ZZM + 9 digits (adjudicated-claim.schema.json member pattern)
DOB = "1950-07-07"  # contracts/examples/adjudicated-claim.02.json
RELEASE = "icd10cm-fy2027"  # contracts/examples/adjudicated-claim.02.json
DOS = "2026-11-06"  # contracts/examples/adjudicated-claim.02.json; inside FY2027 (ONTOLOGY COD-3)
RECEIVED = "2026-11-21"  # contracts/examples/adjudicated-claim.02.json
COLUMN_ONE_FEE = 18500  # data/plan/fee_schedule.csv:67 (ZZ120, nonfacility, 2025-10-01)
COLUMN_TWO_FEE = 20400  # data/plan/fee_schedule.csv:69 (ZZ121, nonfacility, 2025-10-01)
ZZ310_FEE = 18600  # data/plan/fee_schedule.csv:111 (ZZ310, nonfacility, 2025-10-01); billed = fee * units
ZZ310_UNITS = 7  # R-40: one line of 7 units is over the limit of 6 (data/plan/unit_limits.csv:21) on its own
PLACEHOLDER_BILLED = (
    10000  # hand-written amount for lines that nothing denies; no fee is asserted
)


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


def _ids(start: int, count: int) -> list[str]:
    return [f"CLM-2026-{start + i:06d}" for i in range(count)]


def _line(
    number: int,
    procedure: str,
    modifiers: list[str],
    units: int,
    billed_cents: int,
    dos: str,
) -> dict[str, Any]:
    return {
        "line": number,
        "dos": dos,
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


def _pair_claim(
    claim_id: str,
    npi: str,
    modifiers: list[str],
    column_one_modifiers: list[str] | None = None,
    billing_npi: str | None = None,
) -> dict[str, Any]:
    # Pair ZZ120 (column one) with ZZ121 (column two), effective 2025-10-01, modifier_indicator 0
    # (data/plan/ptp_pairs.csv row 1; ONTOLOGY EDT-1 Yes uses the same pair). A bypass modifier never lifts a
    # denial on indicator 0 (ONTOLOGY EDT-2 No: "still denied with EDT-2"). Without a modifier the denial is EDT-1,
    # PLAN-110 (data/plan/reason_codes.csv). A bypass modifier on either line makes it EDT-2, PLAN-111
    # (DATA.md §7.3 labelling: "labelled EDT-2 when either line carries a bypass modifier").
    column_one = column_one_modifiers or []
    law, reason = (
        ("EDT-2", "PLAN-111") if modifiers or column_one else ("EDT-1", "PLAN-110")
    )
    record = _header(claim_id, npi)
    if billing_npi is not None:
        record["billing_npi"] = (
            billing_npi  # R-30 / AUD-1: the provider is the rendering NPI, not this one
        )
    record["lines"] = [
        _line(1, "ZZ120", column_one, 1, COLUMN_ONE_FEE, DOS),
        _line(2, "ZZ121", modifiers, 1, COLUMN_TWO_FEE, DOS),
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


def _single_claim(
    claim_id: str,
    npi: str,
    procedure: str,
    dos: str,
    modifiers: list[str],
    units: int = 1,
) -> dict[str, Any]:
    # One line that nothing denies (edits pass). Used for column-two codes whose partner is not billed (R-25) and
    # for ZZ310 claims of one unit (limit 6, unit_limits.csv:21), which no edit denies.
    record = _header(claim_id, npi)
    record["lines"] = [_line(1, procedure, modifiers, units, PLACEHOLDER_BILLED, dos)]
    record["edits"] = {
        "tables_version": "plan-2026.4",
        "lines": [{"line": 1, "status": "pass"}],
    }
    record["adjudication"] = {
        "lines": [
            {
                "line": 1,
                "allowed_cents": PLACEHOLDER_BILLED,
                "paid_cents": PLACEHOLDER_BILLED,
                "adjustments": [],
            }
        ]
    }
    return record


def _units_claim(
    claim_id: str, npi: str, dos: str = DOS, lines: int = 1, units: int = ZZ310_UNITS
) -> dict[str, Any]:
    # ZZ310 over its limit on one claim (unit_limits.csv:21, adjudication indicator 3). Under R-17 every edit looks at
    # one claim, so each line over the limit within this claim is denied EDT-3 / PLAN-112 (ONTOLOGY EDT-3 Yes/No).
    billed = ZZ310_FEE * units  # fee_schedule.csv:111 times units
    record = _header(claim_id, npi)
    record["lines"] = [
        _line(n, "ZZ310", [], units, billed, dos) for n in range(1, lines + 1)
    ]
    record["edits"] = {
        "tables_version": "plan-2026.4",
        "lines": [
            {"line": n, "status": "deny", "law": "EDT-3", "reason": "PLAN-112"}
            for n in range(1, lines + 1)
        ],
    }
    record["adjudication"] = {
        "lines": [
            {
                "line": n,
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
            for n in range(1, lines + 1)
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
    command = [str(_cli(law)), "--plan", str(PLAN)]  # R-1, R-26
    done = subprocess.run(
        command, input=stdin.encode("utf-8"), capture_output=True, check=False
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


def _assert_valid_inputs(law: str, records: list[dict[str, Any]]) -> None:
    # The hand-written input must itself be a valid adjudicated record (CON-1); a failure here is a fixture bug.
    schema = _schema("adjudicated-claim")
    for record in records:
        errors = _errors(schema, record)
        assert not errors, (
            f"{law}: hand-written input {record['claim_id']} fails adjudicated-claim.schema.json: {errors[:3]}"
        )


def _assert_placement(
    law: str,
    out: list[dict[str, Any]],
    inputs: list[dict[str, Any]],
    expected: dict[str, list[dict[str, Any]]],
) -> None:
    # R-30: a finding is written identically on every claim in its evidence and on no other claim.
    # Every other record must carry "audit":{"findings":[]}. Also: audit changes no amount (AUD-2 Law).
    audited = _schema("audited-claim")
    inputs_by_id = {record["claim_id"]: record for record in inputs}
    assert [record["claim_id"] for record in out] == [
        record["claim_id"] for record in inputs
    ], f"{law}: output claim order differs from input order (G-5)"
    for record in out:
        errors = _errors(audited, record)
        assert not errors, (
            f"{law}: output {record['claim_id']} fails audited-claim.schema.json: {errors[:3]}"
        )
        claim_id = record["claim_id"]
        assert record["audit"]["findings"] == expected.get(claim_id, []), (
            f"{law}: findings on {claim_id} are {record['audit']['findings']}, expected {expected.get(claim_id, [])} (R-30)"
        )
        assert record["adjudication"] == inputs_by_id[claim_id]["adjudication"], (
            f"{law}: audit changed the adjudication (amounts) of {claim_id} (AUD-2 Law)"
        )


def _saturation(evidence: list[str]) -> dict[str, Any]:
    # R-31: bypass-saturation evidence is the B claims, sorted; law EDT-2.
    return {"rule": "bypass-saturation", "law": "EDT-2", "evidence": sorted(evidence)}


def _pair_saturation(
    claim_ids: list[str], npi: str, bypass_count: int
) -> list[dict[str, Any]]:
    # The first bypass_count claims carry XS on the column-two line; the rest carry none (each is still a claim with a
    # column-two line, so it counts in N).
    return [
        _pair_claim(cid, npi, ["XS"] if i < bypass_count else [])
        for i, cid in enumerate(claim_ids)
    ]


def _check_seeded_and_twin() -> None:
    # AUD-1 Yes: provider 1900000028 (6 of 6 column-two lines with XS): flagged.
    # AUD-1 No: twin provider 1900000036 (same claims, 1 of 6 with XS): not flagged.
    # R-31: the seeded finding is exactly {rule, law EDT-2, the six seeded IDs sorted}; R-30: on those six and nowhere else.
    seeded_ids = _ids(301, 6)
    twin_ids = _ids(311, 6)
    seeded = _pair_saturation(seeded_ids, SEEDED_NPI, 6)
    twin = _pair_saturation(twin_ids, TWIN_NPI, 1)
    # Fed in reverse ID order: the evidence must still come out sorted (AUD-2 Law; see the AUD-2 test).
    inputs = list(reversed(seeded + twin))
    _assert_valid_inputs("AUD-1", inputs)
    out = _run_audit("AUD-1", inputs)
    expected = {cid: [_saturation(seeded_ids)] for cid in seeded_ids}
    _assert_placement("AUD-1", out, inputs, expected)


def _check_bypass_on_column_one() -> None:
    # R-25 and AUD-1 Law: bypass saturation reads the bypass modifier only on column-two lines. Six claims of provider
    # 1900000069 (providers.jsonl) carry XS on the column-one line (ZZ120) and none on the column-two line (ZZ121).
    # Each denial is labelled EDT-2 because a line carries a bypass modifier (DATA.md §7.3). B counts 0 of N = 6
    # column-two lines, so nothing fires and every record carries no finding.
    ids = _ids(381, 6)
    inputs = [_pair_claim(cid, "1900000069", [], ["XS"]) for cid in ids]
    _assert_valid_inputs("AUD-1", inputs)
    out = _run_audit("AUD-1", inputs)
    _assert_placement("AUD-1", out, inputs, {})


def _check_billing_key() -> None:
    # AUD-1 Law: "The provider is the claim's rendering_npi." Six claims rendered by 1900000028 (6 of 6 column-two
    # lines with XS, as the seeded twin pattern) and each billed by a different fictional provider from
    # providers.jsonl. Keyed by rendering_npi: one provider with six, all bypassed, so it fires with the six IDs as
    # evidence (R-31). Keyed by billing_npi: six providers with one claim each, so nothing fires.
    billing = [
        "1900000010",
        "1900000036",
        "1900000044",
        "1900000069",
        "1900000077",
        "1900000085",
    ]
    ids = _ids(391, 6)
    inputs = [
        _pair_claim(cid, SEEDED_NPI, ["XS"], billing_npi=bill)
        for cid, bill in zip(ids, billing)
    ]
    _assert_valid_inputs("AUD-1", inputs)
    out = _run_audit("AUD-1", inputs)
    _assert_placement("AUD-1", out, inputs, {cid: [_saturation(ids)] for cid in ids})


def _check_second_seeded_r25() -> None:
    # R-25: provider 1900000051, five one-line claims that nothing denies, each carrying XS. Their column-two codes
    # are column two of pairs that are active on their DOS (ZZ221, ZZ300, ZZ141) or not active on their DOS (ZZ151,
    # ZZ131). The point of R-25 is that pair dates are ignored, so all five count.
    # Fixture shapes: ZZ221 2025-11-27, ZZ151 2026-01-16, ZZ300 2026-01-20, ZZ131 2026-10-02, ZZ141 2026-10-21.
    # R-28: 5 of 5 fires.
    specs = [
        ("ZZ221", "2025-11-27"),
        ("ZZ151", "2026-01-16"),
        ("ZZ300", "2026-01-20"),
        ("ZZ131", "2026-10-02"),
        ("ZZ141", "2026-10-21"),
    ]
    ids = _ids(321, len(specs))
    inputs = [
        _single_claim(cid, SECOND_SEEDED_NPI, code, dos, ["XS"])
        for cid, (code, dos) in zip(ids, specs)
    ]
    _assert_valid_inputs("AUD-1", inputs)
    out = _run_audit("AUD-1", inputs)
    _assert_placement("AUD-1", out, inputs, {cid: [_saturation(ids)] for cid in ids})


def _check_denominator_and_threshold() -> None:
    # R-27: 8 of 10 is flagged (100*8 >= 80*10, inclusive); 7 of 9 is not (700 < 720).
    # Evidence is the B claims only; the three ZZ310 claims (no column-two line, R-27) are added and not in it.
    eight_ids = _ids(331, 10)
    eight = _pair_saturation(eight_ids, SEEDED_NPI, 8)
    zz310_ids = _ids(350, 3)
    zz310 = [_single_claim(cid, SEEDED_NPI, "ZZ310", DOS, [], 1) for cid in zz310_ids]
    inputs = eight + zz310
    _assert_valid_inputs("AUD-1", inputs)
    out = _run_audit("AUD-1", inputs)
    expected = {cid: [_saturation(eight_ids[:8])] for cid in eight_ids[:8]}
    _assert_placement("AUD-1", out, inputs, expected)

    seven_ids = _ids(341, 9)
    seven = _pair_saturation(seven_ids, TWIN_NPI, 7)
    _assert_valid_inputs("AUD-1", seven)
    out7 = _run_audit("AUD-1", seven)
    _assert_placement("AUD-1", out7, seven, {})

    # R-28: "at least 5" is B. 4 of 4 is not flagged (B = 4).
    four_ids = _ids(361, 4)
    four = _pair_saturation(four_ids, TWIN_NPI, 4)
    _assert_valid_inputs("AUD-1", four)
    out4 = _run_audit("AUD-1", four)
    _assert_placement("AUD-1", out4, four, {})


def _check_units_twins() -> None:
    # ONTOLOGY AUD-1 No and R-29: units-ceiling counts claims, not lines. Two claims denied EDT-3 for ZZ310: not flagged.
    # One claim with three denied ZZ310 lines of 4 units each (R-40's per-claim rule, sum 12 > 6): no finding either.
    two_ids = _ids(371, 2)
    two = [_units_claim(cid, TWIN_NPI) for cid in two_ids]
    _assert_valid_inputs("AUD-1", two)
    out = _run_audit("AUD-1", two)
    _assert_placement("AUD-1", out, two, {})

    one = [_units_claim("CLM-2026-000373", TWIN_NPI, lines=3, units=4)]
    _assert_valid_inputs("AUD-1", one)
    out1 = _run_audit("AUD-1", one)
    _assert_placement("AUD-1", out1, one, {})


def test_aud1_seeded_fires_twin_does_not() -> None:
    # AUD-1 Law: each audit rule reads only contract fields of the adjudicated records, plus ptp_pairs.csv and
    # bypass_modifiers.csv (R-26). No rule may read data/fixtures/labels.jsonl.
    _check_seeded_and_twin()
    _check_bypass_on_column_one()
    _check_billing_key()
    _check_second_seeded_r25()
    _check_denominator_and_threshold()
    _check_units_twins()

    rules = AUDIT_SRC / "rules.py"
    assert rules.is_file(), (
        "AUD-1: claims_audit/rules.py does not exist yet (ARCHITECTURE.md §6, R-32)"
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
    # AUD-2 No: {"rule": "units-ceiling", "score": 0.91} (no law, no evidence: refused by the contract).
    # AUD-1 Law: units-ceiling fires at 3 or more claims; exactly three fires (the Yes example).
    # R-30: each of the three output records carries the expected finding.
    ids = ["CLM-2026-000188", "CLM-2026-000190", "CLM-2026-000197"]
    # M10 (verifier follow-up): fed in reverse ID order, so unsorted evidence would show. AUD-2 Law requires the sort:
    # "the claim IDs that are its evidence, sorted".
    inputs = [_units_claim(cid, SEEDED_NPI) for cid in reversed(ids)]
    _assert_valid_inputs("AUD-2", inputs)
    out = _run_audit("AUD-2", inputs)
    expected_finding = {"rule": "units-ceiling", "law": "EDT-3", "evidence": ids}
    _assert_placement("AUD-2", out, inputs, {cid: [expected_finding] for cid in ids})

    for record in out:
        for finding in record["audit"]["findings"]:
            assert set(finding) == {"rule", "law", "evidence"}, (
                f"AUD-2: finding has keys {sorted(finding)}; it is rule, law, evidence and nothing else"
            )
            assert finding["evidence"] == sorted(finding["evidence"]), (
                "AUD-2: evidence must be sorted ascending"
            )

    # AUD-2 No: a finding with a score and no law or evidence must be refused by the contract.
    no_example = copy.deepcopy(out[0])
    no_example["audit"]["findings"] = [{"rule": "units-ceiling", "score": 0.91}]
    assert _errors(_schema("audited-claim"), no_example), (
        "AUD-2: {rule, score} with no law and no evidence passed audited-claim.schema.json"
    )
