# Canonical JSON writer and code normaliser (G-5, CON-1, CON-2). The Java twin is CanonicalJson.java.

from __future__ import annotations

import json
import re
from typing import Any

from pydantic import BaseModel

from claims_contract import models, side_models

_KEBAB = re.compile(r"(?<!^)(?=[A-Z])")  # AppealDecision -> appeal-decision, the schema file name
MODELS: dict[str, type[BaseModel]] = {
    _KEBAB.sub("-", m.__name__).lower(): m for m in (*models.SCHEMAS, *side_models.SCHEMAS)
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
