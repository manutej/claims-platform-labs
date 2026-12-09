"""Canonical JSON writer and code normaliser (G-5, CON-1, CON-2). The Java twin is CanonicalJson.java."""

from __future__ import annotations

import json
from typing import Any

from pydantic import BaseModel

from claims_contract import models

MODELS: dict[str, type[BaseModel]] = {
    "claim": models.Claim,
    "coded-claim": models.CodedClaim,
    "edited-claim": models.EditedClaim,
    "adjudicated-claim": models.AdjudicatedClaim,
    "audited-claim": models.AuditedClaim,
    "reject": models.Reject,
    "appeal": models.Appeal,
    "appeal-decision": models.AppealDecision,
}


def normalize_code(raw: str) -> str:
    """CON-2: a diagnosis or procedure code is stored upper-case with no dot; raw keeps the original."""
    return raw.strip().replace(".", "").upper()


def dumps(value: Any) -> str:
    """G-5: UTF-8 text, keys sorted, no insignificant spaces, one record per line (trailing LF)."""
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False) + "\n"


def roundtrip(schema: str, text: str) -> str:
    """CON-1: read a record with its hand-written model and write it back canonically."""
    model = MODELS[schema].model_validate_json(text)
    return dumps(model.model_dump(mode="json", exclude_none=True))
