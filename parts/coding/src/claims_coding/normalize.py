"""COD-1: canonicalise a diagnosis code without losing a character."""

from __future__ import annotations


def normalize(raw: str) -> str:
    """COD-1: trim, upper-case and remove one dot; remove nothing else, never shorten.

    A placeholder ``X`` and a 7th character are data and stay. A result outside 3 to 7 characters
    is returned as is: it is billable in no release, so COD-2 refuses it.
    """
    return raw.strip().upper().replace(".", "", 1)
