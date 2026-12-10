"""COD-4: sequence and uniqueness of the diagnoses on one claim."""

from __future__ import annotations

EXTERNAL_CAUSE_LETTERS = "VWXY"


def sequence_law(codes: list[str]) -> str | None:
    """COD-4: refuse an external-cause first-listed code, or a code that appears twice."""
    if codes and codes[0][0] in EXTERNAL_CAUSE_LETTERS:
        return "COD-4"
    if len(set(codes)) != len(codes):
        return "COD-4"
    return None
