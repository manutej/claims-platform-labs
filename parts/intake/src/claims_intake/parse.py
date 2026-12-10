"""Field mapping from the FHIR-shaped input to the internal record (contracts/FHIR-MAPPING.md) and INT-3 amounts."""

from __future__ import annotations

import re
from typing import Any

from claims_contract.canonical import normalize_code

_AMOUNT = re.compile(r"[0-9]+(\.[0-9]{1,2})?")
_SHAPE = re.compile(r"[0-9]+(\.[0-9]+)?")  # claim-input.schema.json net.value pattern; fullmatch, never `$`


def to_cents(text: str) -> int | None:
    """INT-3 and G-2: decimal text with at most two decimals becomes integer cents exactly; anything else is None."""
    if not isinstance(text, str) or not _AMOUNT.fullmatch(text):
        return None
    whole, _, fraction = text.partition(".")
    return int(whole) * 100 + int(fraction.ljust(2, "0") or "0")


def _first_code(concept: dict[str, Any]) -> str:
    return str(concept["coding"][0]["code"])


def _parse_line(item: dict[str, Any], dx: list[int]) -> dict[str, Any]:
    if not _SHAPE.fullmatch(str(item["net"]["value"])):
        raise ValueError("net.value is not decimal text")
    modifiers = sorted(_first_code(m) for m in item.get("modifier", []))  # CON-2: sorted array
    return {
        "line": item["sequence"],
        "dos": item["servicedDate"],
        "pos": _first_code(item["locationCodeableConcept"]),
        "procedure": normalize_code(_first_code(item["productOrService"])),
        "modifiers": modifiers,
        "units": item["quantity"]["value"],
        "billed_cents": to_cents(item["net"]["value"]),  # None when INT-3 will refuse it
        "dx": dx,  # R-37: every diagnosis seq, ascending, on every line
    }


def parse_claim(raw: dict[str, Any]) -> dict[str, Any]:
    """FHIR-MAPPING rows 1-16. Raises KeyError, IndexError or TypeError when the input is not a claim-input record."""
    if raw["resourceType"] != "Claim":
        raise ValueError("resourceType must be Claim")
    patient = raw["contained"][0]
    diagnoses = [
        {"seq": d["sequence"], "raw": _first_code(d["diagnosisCodeableConcept"])}  # CON-2: raw is never rewritten
        for d in raw["diagnosis"]
    ]
    if not raw["item"]:
        raise ValueError("a claim needs at least one line")
    dx = sorted(d["seq"] for d in diagnoses)
    return {
        "schema_version": "1.0",
        "claim_id": raw["id"],
        "received_date": raw["created"][:10],
        "member": {"member_id": patient["identifier"][0]["value"], "dob": patient["birthDate"]},
        "billing_npi": raw["provider"]["identifier"]["value"],
        "rendering_npi": raw["careTeam"][0]["provider"]["identifier"]["value"],
        "diagnoses": diagnoses,
        "lines": [_parse_line(item, dx) for item in raw["item"]],
    }
