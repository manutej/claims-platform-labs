"""COD-1: canonicalise a diagnosis code without losing a character."""

from __future__ import annotations

MIN_LENGTH = 3
MAX_LENGTH = 7


def normalize(raw: str) -> str:
    """COD-1: trim, upper-case and remove one dot; remove nothing else, never shorten.

    The result is 3 to 7 characters. A placeholder ``X`` and a 7th character are data and stay.
    Raises ValueError when the result is outside 3 to 7 characters.
    """
    code = raw.strip().upper().replace(".", "", 1)
    if not MIN_LENGTH <= len(code) <= MAX_LENGTH:
        raise ValueError(
            f"COD-1: {raw!r} does not normalize to {MIN_LENGTH} to {MAX_LENGTH} characters"
        )
    return code
