"""claims-audit: adjudicated-claim JSONL on stdin, audited-claim JSONL on stdout (R-1, R-32)."""

from __future__ import annotations

import argparse
import csv
import sys
from pathlib import Path
from typing import IO

from claims_contract import canonical
from claims_contract.models import AdjudicatedClaim, AuditedClaim
from pydantic import ValidationError

from claims_audit import rules

EXIT_FAILED = 1  # R-1: anything other than a usage error (argparse exits 2 itself)


def _plan_column(path: Path, column: str) -> frozenset[str]:
    """R-26: one column of a plan table; the first line is a '#' banner (data/plan/*.csv)."""
    with path.open(encoding="utf-8", newline="") as handle:
        rows = csv.DictReader(line for line in handle if not line.startswith("#"))
        return frozenset(row[column] for row in rows)


def _read_records(stream: IO[str]) -> list[AdjudicatedClaim]:
    """R-1: one adjudicated record per non-blank line; a bad line is named by number, never by content (G-4)."""
    records: list[AdjudicatedClaim] = []
    for number, line in enumerate(stream, start=1):
        if line.strip():
            try:
                records.append(AdjudicatedClaim.model_validate_json(line))
            except ValidationError as error:
                raise ValueError(
                    f"input line {number} is not an adjudicated-claim record"
                ) from error
    return records


def _audit(records: list[AdjudicatedClaim], plan: Path) -> list[AuditedClaim]:
    """AUD-1, AUD-2: run both rules, then add each claim's findings; amounts are untouched."""
    column_two = _plan_column(plan / "ptp_pairs.csv", "column2")
    bypass = _plan_column(plan / "bypass_modifiers.csv", "modifier")
    found = rules.bypass_saturation(records, column_two, bypass) + rules.units_ceiling(
        records
    )
    return [
        AuditedClaim(
            **{name: getattr(r, name) for name in AdjudicatedClaim.model_fields},
            audit={"findings": rules.findings_for(found, r.claim_id)},  # type: ignore[arg-type]
        )
        for r in records
    ]


def main(argv: list[str] | None = None) -> int:
    """R-1: exit 0 when the run finished, 2 for a usage error, 1 for anything else."""
    parser = argparse.ArgumentParser(prog="claims-audit")
    parser.add_argument("--plan", type=Path, default=Path("data/plan"))
    args = parser.parse_args(argv)
    try:
        audited = _audit(_read_records(sys.stdin), args.plan)
    except (OSError, ValueError, KeyError) as error:
        print(f"claims-audit: {type(error).__name__}: {error}", file=sys.stderr)
        return EXIT_FAILED
    for record in audited:
        sys.stdout.write(
            canonical.dumps(record.model_dump(mode="json", exclude_none=True))
        )
    return 0
