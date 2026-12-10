# Hand-written Pydantic v2 models, one per contracts/*.schema.json (CON-1). Not generated.

from __future__ import annotations

from typing import Annotated, Literal

from pydantic import AfterValidator, BaseModel, ConfigDict, Field, StrictInt, StrictStr, model_validator


def _sorted(value: list[str]) -> list[str]:
    """CON-2 (modifiers) and AUD-2 (evidence): the array must already be sorted and unique."""
    if value != sorted(set(value)):
        raise ValueError("must be sorted and unique")
    return value


Date = Annotated[StrictStr, Field(pattern=r"^\d{4}-\d{2}-\d{2}$")]  # CON-2: YYYY-MM-DD
Cents = Annotated[StrictInt, Field(ge=0)]  # CON-2 and G-2: integer cents
Seq = Annotated[StrictInt, Field(ge=1)]
Law = Annotated[StrictStr, Field(pattern=r"^[A-Z]{3}-\d$")]
Reason = Annotated[StrictStr, Field(pattern=r"^[A-Z]{4}-\d{3}$")]
ClaimId = Annotated[StrictStr, Field(pattern=r"^CLM-\d{4}-\d{6}$")]
Version = Annotated[StrictStr, Field(pattern=r"^\d+\.\d+$")]  # CON-3: MAJOR.MINOR
Npi = Annotated[StrictStr, Field(pattern=r"^[12]\d{9}$")]
Pos = Annotated[StrictStr, Field(pattern=r"^\d{2}$")]
Modifiers = Annotated[list[Annotated[StrictStr, Field(pattern=r"^[A-Z0-9]{2}$")]], AfterValidator(_sorted)]
EvidenceIds = Annotated[list[ClaimId], Field(min_length=1), AfterValidator(_sorted)]


class Rec(BaseModel):
    # CON-1: no field outside the schema (additionalProperties false) and nothing coerced.
    model_config = ConfigDict(extra="forbid", frozen=True, strict=True)


class Member(Rec):
    member_id: Annotated[StrictStr, Field(pattern=r"^ZZM\d{9}$")]
    dob: Date


class Diagnosis(Rec):
    seq: Seq
    raw: Annotated[StrictStr, Field(min_length=1)]  # CON-2: the original text, never rewritten


class Line(Rec):
    line: Seq
    dos: Date
    pos: Pos
    procedure: Annotated[StrictStr, Field(pattern=r"^[A-Z0-9]{5}$")]
    modifiers: Modifiers
    units: Seq
    billed_cents: Cents
    dx: list[Seq]


class Claim(Rec):
    # claim.schema.json: the intake record.
    schema_version: Version
    claim_id: ClaimId
    received_date: Date
    member: Member
    billing_npi: Npi
    rendering_npi: Npi
    diagnoses: Annotated[list[Diagnosis], Field(min_length=1)]
    lines: Annotated[list[Line], Field(min_length=1)]


class CodedDx(Rec):
    seq: Seq
    code: Annotated[StrictStr, Field(pattern=r"^[A-Z0-9]{3,7}$")]  # CON-2: upper-case, no dot


class Coding(Rec):
    release_id: Annotated[StrictStr, Field(pattern=r"^icd10cm-fy\d{4}$")]
    status: Literal["accepted", "rejected"]
    diagnoses: list[CodedDx]


class EditLine(Rec):
    line: Seq
    status: Literal["pass", "deny"]
    law: Law | None = None
    reason: Reason | None = None

    @model_validator(mode="after")
    def _deny_names_law(self) -> EditLine:
        """G-6: a denial names its law and one reason code; a pass names neither."""
        if (self.status == "deny") != (self.law is not None and self.reason is not None):
            raise ValueError("deny needs law and reason; pass has neither")
        return self


class Edits(Rec):
    tables_version: Annotated[StrictStr, Field(pattern=r"^plan-\d{4}\.\d+$")]
    lines: list[EditLine]


class Adjustment(Rec):
    group: Literal["PLAN", "MEMB"]
    reason: Reason
    amount_cents: Cents
    law: Law


class Denial(Rec):
    law: Law
    reason: Reason


class AdjLine(Rec):
    line: Seq
    allowed_cents: Cents
    paid_cents: Cents
    adjustments: list[Adjustment]
    denial: Denial | None = None


class Adjudication(Rec):
    lines: list[AdjLine]


class Finding(Rec):
    rule: Annotated[StrictStr, Field(pattern=r"^[a-z]+(-[a-z]+)*$")]
    law: Law
    evidence: EvidenceIds


class Audit(Rec):
    findings: list[Finding]


# CON-3: each later stage subclasses the earlier record and adds exactly one section.
class CodedClaim(Claim):
    coding: Coding


class EditedClaim(CodedClaim):
    edits: Edits


class AdjudicatedClaim(EditedClaim):
    adjudication: Adjudication


class AuditedClaim(AdjudicatedClaim):
    audit: Audit


SCHEMAS = (Claim, CodedClaim, EditedClaim, AdjudicatedClaim, AuditedClaim)  # the schema files, in stage order
