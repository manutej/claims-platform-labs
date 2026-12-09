"""Acceptance tests for the shared contract: CON-1, CON-2, CON-3 (spec/ONTOLOGY.md).

Written from the law statements and their Yes/No examples only. Each expected value carries its source in a comment.

Product entry points the spec does not name (the interface the green cell must provide, see RED-RUN.md):
  claims_contract.canonical.roundtrip(schema: str, text: str) -> str   parse with the hand-written model, write canonical text
  claims_contract.canonical.normalize_code(raw: str) -> str            diagnosis or procedure code in its stored form

A missing entry point is an assertion failure, not an import error.
"""

from __future__ import annotations

import copy
import importlib
import importlib.util
import json
from collections.abc import Callable
from pathlib import Path
from typing import Any, cast

import jsonschema  # type: ignore[import-untyped]  # no types-jsonschema in the lock; adding it is a build change

REPO = Path(__file__).resolve().parent.parent
CONTRACTS = REPO / "contracts"
FIXTURES = Path(__file__).resolve().parent / "fixtures" / "contract"
CANON = "claims_contract.canonical"
EXAMPLES = sorted(FIXTURES.glob("*.json"))


def _product(attr: str) -> Callable[..., Any]:
    """Look up a product entry point by reflection; each missing piece is an assertion."""
    try:
        found = importlib.util.find_spec(CANON) is not None
    except ModuleNotFoundError:
        found = False
    assert found, f"{CANON} does not exist yet"
    module = importlib.import_module(CANON)
    assert hasattr(module, attr), f"{CANON}.{attr} does not exist yet"
    fn = getattr(module, attr)
    assert callable(fn), f"{CANON}.{attr} is not callable"
    return cast(Callable[..., Any], fn)


def _schema(name: str) -> dict[str, Any]:
    path = CONTRACTS / f"{name}.schema.json"
    assert path.is_file(), f"contracts/{name}.schema.json does not exist yet"
    return cast(dict[str, Any], json.loads(path.read_text(encoding="utf-8")))


def _errors(schema: dict[str, Any], record: Any) -> list[str]:
    validator = jsonschema.Draft202012Validator(schema)
    return [error.message for error in validator.iter_errors(record)]


def _canonical(value: Any) -> str:
    # G-5 Law: "JSON is written canonically (UTF-8, keys sorted, no insignificant spaces)".
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False)


def _schema_name(path: Path) -> str:
    # Fixture names are "<schema>.<NN>.json", e.g. adjudicated-claim.01.json.
    return path.name.split(".")[0]


def test_con1_examples_validate_and_round_trip() -> None:
    # CON-1 Law: each side must read every example and write it back byte-identically.
    # CON-1 Yes: adjudicated-claim.01.json round-trips through claims_contract.
    roundtrip = _product("roundtrip")
    assert EXAMPLES, "CON-1: no hand-written examples under acceptance/fixtures/contract/"
    for path in EXAMPLES:
        text = path.read_text(encoding="utf-8")
        name = _schema_name(path)
        assert roundtrip(name, text) == text, f"CON-1: {path.name} does not write back byte-identically"
        # CON-1 Law: every record validates against its stage schema (draft 2020-12, additionalProperties false).
        errors = _errors(_schema(name), json.loads(text))
        assert not errors, f"CON-1: {path.name} fails its schema: {errors[:3]}"


def test_con2_canonical_forms() -> None:
    # CON-2 Yes: {"raw": "s72.001a", "code": "S72001A"}
    normalize_code = _product("normalize_code")
    assert normalize_code("s72.001a") == "S72001A", "CON-2: raw s72.001a must store as S72001A"
    # CON-2 Law: codes are stored upper-case with no dot (a dot is removed, not kept).
    assert normalize_code("S72.001A") == "S72001A", "CON-2: a dotted code must be stored without its dot"

    # CON-2 Law: the original text is kept beside the canonical form as raw, and is never rewritten.
    roundtrip = _product("roundtrip")
    text = (FIXTURES / "adjudicated-claim.01.json").read_text(encoding="utf-8")
    record = json.loads(roundtrip("adjudicated-claim", text))
    assert record["diagnoses"][0]["raw"] == "s72.001a", "CON-2: raw diagnosis text was rewritten"
    assert record["coding"]["diagnoses"][0]["code"] == "S72001A", "CON-2: canonical code is wrong"

    # CON-2 No: {"code": "S72.001A"} (dot stored) must not validate against the schema.
    dotted = copy.deepcopy(json.loads(text))
    dotted["coding"]["diagnoses"][0]["code"] = "S72.001A"
    assert _errors(_schema("adjudicated-claim"), dotted), "CON-2: a dotted stored code validates against the schema"


def test_con3_earlier_sections_unchanged() -> None:
    # CON-3 Law: a stage adds one section and leaves every earlier section byte-identical.
    roundtrip = _product("roundtrip")
    coded = json.loads(
        roundtrip("coded-claim", (FIXTURES / "coded-claim.01.json").read_text(encoding="utf-8"))
    )
    adjudicated = json.loads(
        roundtrip("adjudicated-claim", (FIXTURES / "adjudicated-claim.01.json").read_text(encoding="utf-8"))
    )
    # CON-3 Yes: the coding section of an adjudicated record equals the coding section the coding stage wrote.
    assert _canonical(adjudicated["coding"]) == _canonical(coded["coding"]), (
        "CON-3: the adjudicated coding section differs from the coding stage's section"
    )
    for section in coded:
        assert _canonical(adjudicated[section]) == _canonical(coded[section]), (
            f"CON-3: earlier section {section!r} was rewritten by a later stage"
        )
    # CON-3 Law: the later stages add exactly edits and adjudication at the top level.
    assert set(adjudicated) - set(coded) == {"edits", "adjudication"}, "CON-3: top-level sections added are wrong"
