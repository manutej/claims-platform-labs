"""The intake stage: stdin JSONL in, claims on stdout, refusals on --rejects (R-1, G-5, G-6)."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

from claims_contract.canonical import dumps
from claims_contract.models import Claim
from claims_contract.side_models import Reject

from claims_intake import dedupe, log, npi, parse, procedure

REASONS = {"INT-1": "INTK-001", "INT-2": "INTK-002", "INT-3": "INTK-003"}


def refusing_law(claim: dict[str, Any], profile: str, table: procedure.Windows, seen: set[dedupe.Key]) -> str | None:
    """G-6 and R-35: the first law that refuses the claim, in law-number order, or None."""
    if not (npi.check_npi(claim["billing_npi"], profile) and npi.check_npi(claim["rendering_npi"], profile)):
        return "INT-1"
    if all(line["billed_cents"] is not None for line in claim["lines"]) and dedupe.is_duplicate(claim, seen):
        return "INT-2"
    for line in claim["lines"]:
        if line["billed_cents"] is None or not procedure.is_active(line["procedure"], line["dos"], table):
            return "INT-3"
    return None


def reject_record(claim_id: str, law: str) -> str:
    """G-6: a reject names its stage, its law and one reason code."""
    reject = Reject(schema_version="1.0", claim_id=claim_id, stage="intake", law=law, reason=REASONS[law])
    return dumps(reject.model_dump(mode="json"))


def run(lines: list[str], profile: str, table: procedure.Windows, rejects: Any) -> int:
    """Process the whole input of one run (G-5, W3-1). Returns the exit code: 0, or 1 naming the bad input line number.

    Decisions are made in claim-ID order (the lowest ID of a duplicate set is kept, whatever the input order); output
    and rejects are then written in input order (G-5)."""
    claims: list[dict[str, Any]] = []
    for number, text in enumerate(lines, start=1):
        if not text.strip():
            continue
        try:
            claims.append(parse.parse_claim(json.loads(text)))
        except (ValueError, KeyError, IndexError, TypeError):
            print(f"intake: input line {number} is not a claim-input record", file=sys.stderr)
            return 1
    seen: set[dedupe.Key] = set()
    verdict: dict[int, str | None] = {}
    for index in sorted(range(len(claims)), key=lambda i: (claims[i]["claim_id"], i)):
        verdict[index] = refusing_law(claims[index], profile, table, seen)
        if verdict[index] is None:
            dedupe.remember(claims[index], seen)
    for index, claim in enumerate(claims):
        law = verdict[index]
        if law is not None:
            rejects.write(reject_record(claim["claim_id"], law))
            log.warn_reject(claim["claim_id"], law)
        else:
            sys.stdout.write(dumps(Claim.model_validate(claim).model_dump(mode="json")))
    return 0


def main(argv: list[str] | None = None) -> int:
    """Console script `claims-intake` (R-7)."""
    parser = argparse.ArgumentParser(prog="claims-intake", description="Validate claim input (INT-1, INT-2, INT-3).")
    parser.add_argument("--profile", choices=sorted(npi.PROFILE_CONSTANTS), default="fictional")
    parser.add_argument("--reference", type=Path, default=Path("data"))
    parser.add_argument("--rejects", type=Path, required=True)
    args = parser.parse_args(argv)
    try:
        table = procedure.load_table(args.reference)
    except OSError:
        print("intake: cannot read the reference tables under --reference", file=sys.stderr)
        return 1
    with args.rejects.open("a", encoding="utf-8") as rejects:
        return run(sys.stdin.read().splitlines(), args.profile, table, rejects)
