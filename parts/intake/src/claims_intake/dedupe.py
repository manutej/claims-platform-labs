"""INT-2: a duplicate is the same service, not merely the same code on the same day."""

from __future__ import annotations

from typing import Any

Key = tuple[Any, ...]


def duplicate_key(claim: dict[str, Any], line: dict[str, Any]) -> Key:
    """INT-2: (member ID, rendering NPI, DOS, procedure, sorted modifiers, units, billed cents); not billing NPI."""
    return (
        claim["member"]["member_id"],
        claim["rendering_npi"],
        line["dos"],
        line["procedure"],
        tuple(line["modifiers"]),
        line["units"],
        line["billed_cents"],
    )


def is_duplicate(claim: dict[str, Any], seen: set[Key]) -> bool:
    """INT-2: refused only when every line matches a line of a claim already accepted in this run."""
    return bool(claim["lines"]) and all(duplicate_key(claim, line) in seen for line in claim["lines"])


def remember(claim: dict[str, Any], seen: set[Key]) -> None:
    """INT-2: record the line keys of an accepted claim."""
    seen.update(duplicate_key(claim, line) for line in claim["lines"])
