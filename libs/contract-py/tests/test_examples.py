"""Part-level checks over contracts/examples (all 16), beyond the acceptance tests. Laws: CON-1, CON-2, CON-3, G-6."""

from __future__ import annotations

import itertools
import json
from pathlib import Path
from typing import Any

import jsonschema  # type: ignore[import-untyped]
import pytest
from pydantic import ValidationError

from claims_contract.canonical import MODELS, roundtrip

CONTRACTS = Path(__file__).resolve().parents[3] / "contracts"
EXAMPLES = sorted((CONTRACTS / "examples").glob("*.json"))
CHAIN = ["claim", "coded-claim", "edited-claim", "adjudicated-claim", "audited-claim"]


def _schema(name: str) -> dict[str, Any]:
    loaded: dict[str, Any] = json.loads((CONTRACTS / f"{name}.schema.json").read_text(encoding="utf-8"))
    return loaded


def test_there_are_sixteen_examples_for_eight_schemas() -> None:
    assert len(EXAMPLES) == 16
    assert {p.name.split(".")[0] for p in EXAMPLES} == set(MODELS)


@pytest.mark.parametrize("path", EXAMPLES, ids=lambda p: p.name)
def test_con1_example_validates_and_writes_back_identically(path: Path) -> None:
    text = path.read_text(encoding="utf-8")
    name = path.name.split(".")[0]
    jsonschema.Draft202012Validator(_schema(name)).validate(json.loads(text))
    assert roundtrip(name, text) == text


def test_con3_each_schema_is_the_previous_one_plus_one_section() -> None:
    for earlier, later in itertools.pairwise(CHAIN):
        before, after = _schema(earlier)["properties"], _schema(later)["properties"]
        assert set(after) - set(before) == {
            {
                "coded-claim": "coding",
                "edited-claim": "edits",
                "adjudicated-claim": "adjudication",
                "audited-claim": "audit",
            }[later]
        }
        assert all(after[key] == value for key, value in before.items())


def test_con3_chain_examples_keep_earlier_sections_byte_identical() -> None:
    for number in ("01", "02"):
        records = [
            json.loads((CONTRACTS / "examples" / f"{n}.{number}.json").read_text(encoding="utf-8")) for n in CHAIN
        ]
        for earlier, later in itertools.pairwise(records):
            assert all(
                json.dumps(later[k], sort_keys=True) == json.dumps(v, sort_keys=True) for k, v in earlier.items()
            )


def _example(name: str) -> dict[str, Any]:
    loaded: dict[str, Any] = json.loads((CONTRACTS / "examples" / f"{name}.01.json").read_text(encoding="utf-8"))
    return loaded


def test_con1_renamed_field_is_refused_by_model_and_schema() -> None:
    record = _example("adjudicated-claim")
    record["adjudication"]["lines"][0]["paidCents"] = record["adjudication"]["lines"][0].pop("paid_cents")
    with pytest.raises(ValidationError):
        MODELS["adjudicated-claim"].model_validate(record)
    assert not jsonschema.Draft202012Validator(_schema("adjudicated-claim")).is_valid(record)


def test_con2_dotted_code_and_unsorted_modifiers_are_refused() -> None:
    dotted = _example("coded-claim")
    dotted["coding"]["diagnoses"][0]["code"] = "S72.001A"
    unsorted = _example("claim")
    unsorted["lines"][0]["modifiers"] = ["XS", "RT"]
    for record, kind in ((dotted, "coded-claim"), (unsorted, "claim")):
        with pytest.raises(ValidationError):
            MODELS[kind].model_validate(record)


def test_g6_a_denied_edit_line_must_name_law_and_reason() -> None:
    record = _example("edited-claim")
    record["edits"]["lines"][0]["status"] = "deny"
    with pytest.raises(ValidationError):
        MODELS["edited-claim"].model_validate(record)
    assert not jsonschema.Draft202012Validator(_schema("edited-claim")).is_valid(record)
