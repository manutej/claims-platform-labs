"""The committed fixture files, not the generator's output, carry the counts DATA.md §4 and §7 fix.

A deleted or added line in data/fixtures/ must turn this red even when nobody runs the bun generator check.
"""
import json
from pathlib import Path

FIXTURES = Path(__file__).resolve().parents[2] / "data" / "fixtures"


def _lines(name: str) -> list[dict[str, object]]:
    text = (FIXTURES / name).read_text(encoding="utf-8")
    return [json.loads(line) for line in text.splitlines() if line.strip()]


def test_committed_claims_count_is_236() -> None:
    # DATA.md §4: 236 claims (200 clean, 36 edge, §7.3).
    assert len(_lines("claims.jsonl")) == 236


def test_committed_appeals_count_is_12() -> None:
    # DATA.md §4: 12 appeals.
    assert len(_lines("appeals.jsonl")) == 12


def test_every_committed_claim_has_exactly_one_label() -> None:
    # DATA.md §7.2: labels are {case, claim_id}, one per claim.
    claim_ids = [str(c["id"]) for c in _lines("claims.jsonl")]  # FHIR Claim.id
    label_ids = [str(lab["claim_id"]) for lab in _lines("labels.jsonl")]
    assert len(set(claim_ids)) == len(claim_ids)
    assert sorted(label_ids) == sorted(claim_ids)
