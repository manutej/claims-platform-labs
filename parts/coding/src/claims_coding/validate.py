"""COD-2 and COD-3: validate one diagnosis code on a date of service."""

from __future__ import annotations

from claims_coding.codeset import CodeSetRegistry, is_billable


def validate_dx(code: str, dos: str, registry: CodeSetRegistry) -> str | None:
    """COD-3 and COD-2: None when billable in the release in force on dos, else the refusing law ID.

    Billable in some other release: COD-3 (a real code, the wrong date). Billable in none: COD-2.
    """
    release = registry.release_for(dos)
    if release is not None and is_billable(code, release.table):
        return None
    if any(is_billable(code, other.table) for other in registry.releases):
        return "COD-3"
    return "COD-2"
