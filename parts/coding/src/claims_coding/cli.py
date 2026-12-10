"""The coding stage: claims on stdin, coded claims on stdout, refusals on --rejects (R-1, R-35)."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

from claims_contract.canonical import dumps
from claims_contract.models import CodedClaim
from claims_contract.side_models import Reject

from claims_coding.age import age_law
from claims_coding.codeset import CodeSetRegistry, load_registry
from claims_coding.normalize import normalize
from claims_coding.sequencing import sequence_law
from claims_coding.validate import validate_dx

REASONS = {
    "COD-2": "CODE-010",
    "COD-3": "CODE-010",
    "COD-4": "CODE-011",
    "COD-5": "CODE-012",
}


def refusing_law(
    claim: dict[str, Any],
    codes: list[str],
    dos: str,
    registry: CodeSetRegistry,
    edits: Path,
) -> str | None:
    """R-35: the first law that refuses the claim: COD-2 and COD-3 by seq, then COD-4, then COD-5."""
    for code in codes:
        law = validate_dx(code, dos, registry)
        if law is not None:
            return law
    law = sequence_law(codes)
    if law is not None:
        return law
    for code in codes:
        law = age_law(code, claim["member"]["dob"], dos, edits)
        if law is not None:
            return law
    return None


def code_claim(
    claim: dict[str, Any], registry: CodeSetRegistry, edits: Path
) -> CodedClaim | Reject:
    """COD-1 to COD-5: the coded claim when accepted, else a reject (G-6)."""
    ordered = sorted(claim["diagnoses"], key=lambda dx: dx["seq"])
    codes = [normalize(dx["raw"]) for dx in ordered]
    dos = min(
        line["dos"] for line in claim["lines"]
    )  # ONTOLOGY COD: the earliest line DOS
    release = registry.release_for(dos)
    law = refusing_law(claim, codes, dos, registry, edits)
    if law is not None or release is None:
        law = law or "COD-3"
        return Reject(
            schema_version="1.0",
            claim_id=claim["claim_id"],
            stage="coding",
            law=law,
            reason=REASONS[law],
        )
    diagnoses = [
        {"seq": dx["seq"], "code": code}
        for dx, code in zip(ordered, codes, strict=True)
    ]
    claim["coding"] = {
        "release_id": release.id,
        "status": "accepted",
        "diagnoses": diagnoses,
    }
    return CodedClaim.model_validate(claim)


def run(lines: list[str], registry: CodeSetRegistry, edits: Path, rejects: Any) -> int:
    """Code every input line. Returns 0, or 1 naming the bad input line number."""
    for number, text in enumerate(lines, start=1):
        if not text.strip():
            continue
        try:
            out = code_claim(json.loads(text), registry, edits)
        except (ValueError, KeyError, TypeError):
            print(f"coding: input line {number} is not a claim record", file=sys.stderr)
            return 1
        target = rejects if isinstance(out, Reject) else sys.stdout
        target.write(dumps(out.model_dump(mode="json")))
    return 0


def main(argv: list[str] | None = None) -> int:
    """Console script ``claims-coding`` (R-1)."""
    parser = argparse.ArgumentParser(
        prog="claims-coding", description="Code claims (COD-1 to COD-5)."
    )
    parser.add_argument("--reference", type=Path, default=Path("data"))
    parser.add_argument("--rejects", type=Path, required=True)
    args = parser.parse_args(argv)
    try:
        registry = load_registry(args.reference)
    except (OSError, ValueError, KeyError):
        print(
            "coding: cannot read the reference tables under --reference",
            file=sys.stderr,
        )
        return 1
    with args.rejects.open("a", encoding="utf-8") as rejects:
        return run(
            sys.stdin.read().splitlines(),
            registry,
            args.reference / "mce" / "age_edits.tsv",
            rejects,
        )
