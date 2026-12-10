"""The two audit rules (AUD-1) and the findings they write (AUD-2). Pure functions of one run's records (G-5)."""

from __future__ import annotations

from collections import defaultdict
from collections.abc import Iterable, Sequence

from claims_contract.models import AdjudicatedClaim, Finding

MIN_BYPASS_CLAIMS = 5  # AUD-1, R-28: B must be at least 5
BYPASS_SHARE_PERCENT = 80  # AUD-1, R-27: B is at least 80 percent of N
MIN_UNITS_CLAIMS = 3  # AUD-1: three or more claims


def _by_provider(
    records: Sequence[AdjudicatedClaim],
) -> dict[str, list[AdjudicatedClaim]]:
    """AUD-1: the provider is the claim's rendering_npi."""
    groups: dict[str, list[AdjudicatedClaim]] = defaultdict(list)
    for record in records:
        groups[record.rendering_npi].append(record)
    return groups


def _has_column_two_line(record: AdjudicatedClaim, column_two: frozenset[str]) -> bool:
    """AUD-1 / R-25: a column-two line is any line whose procedure is in the column2 table, whatever the dates."""
    return any(line.procedure in column_two for line in record.lines)


def _has_bypass_on_column_two(
    record: AdjudicatedClaim, column_two: frozenset[str], bypass: frozenset[str]
) -> bool:
    """AUD-1 / R-27: a column-two line of this claim carries a bypass modifier."""
    return any(
        line.procedure in column_two and not bypass.isdisjoint(line.modifiers)
        for line in record.lines
    )


def _saturation_fires(bypass_claims: int, column_two_claims: int) -> bool:
    """AUD-1 / R-27 / R-28: B >= 5 and 100 * B >= 80 * N, in integers."""
    return (
        bypass_claims >= MIN_BYPASS_CLAIMS
        and 100 * bypass_claims >= BYPASS_SHARE_PERCENT * column_two_claims
    )


def bypass_saturation(
    records: Sequence[AdjudicatedClaim],
    column_two: frozenset[str],
    bypass: frozenset[str],
) -> list[Finding]:
    """AUD-1 (law EDT-2, R-31): a provider whose column-two claims mostly carry a bypass modifier.

    N is the provider's claims with a column-two line; B those where such a line has a bypass modifier.
    Evidence is the B claims, sorted.
    """
    findings: list[Finding] = []
    for group in _by_provider(records).values():
        with_column_two = [r for r in group if _has_column_two_line(r, column_two)]
        with_bypass = [
            r
            for r in with_column_two
            if _has_bypass_on_column_two(r, column_two, bypass)
        ]
        if _saturation_fires(len(with_bypass), len(with_column_two)):
            evidence = sorted(r.claim_id for r in with_bypass)
            findings.append(
                Finding(rule="bypass-saturation", law="EDT-2", evidence=evidence)
            )
    return findings


def _edt3_denied_codes(record: AdjudicatedClaim) -> set[str]:
    """AUD-1 (EDT-3): the procedure codes with at least one line of this claim denied under EDT-3."""
    denied = {
        e.line for e in record.edits.lines if e.status == "deny" and e.law == "EDT-3"
    }
    return {line.procedure for line in record.lines if line.line in denied}


def units_ceiling(records: Sequence[AdjudicatedClaim]) -> list[Finding]:
    """AUD-1 (law EDT-3, R-29, R-31): a provider with 3 or more claims denied EDT-3 for one code.

    A claim counts once however many of its lines are denied. Evidence is those claims, sorted.
    """
    findings: list[Finding] = []
    for group in _by_provider(records).values():
        claims_by_code: dict[str, set[str]] = defaultdict(set)
        for record in group:
            for code in _edt3_denied_codes(record):
                claims_by_code[code].add(record.claim_id)
        for code in sorted(claims_by_code):
            if len(claims_by_code[code]) >= MIN_UNITS_CLAIMS:
                evidence = sorted(claims_by_code[code])
                findings.append(
                    Finding(rule="units-ceiling", law="EDT-3", evidence=evidence)
                )
    return findings


def findings_for(findings: Iterable[Finding], claim_id: str) -> list[Finding]:
    """AUD-2 / R-30: a finding is written on every claim in its evidence and on no other claim."""
    return [f for f in findings if claim_id in f.evidence]
