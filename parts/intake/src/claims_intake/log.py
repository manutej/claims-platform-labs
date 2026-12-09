"""G-4: a log line carries the claim ID and the law ID, never claim content."""

from __future__ import annotations

import sys


def warn_reject(claim_id: str, law: str) -> None:
    """G-4: WARN intake reject claim_id=... law=... on stderr."""
    print(f"WARN intake reject claim_id={claim_id} law={law}", file=sys.stderr)
