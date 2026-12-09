# Records outside the claim chain: reject (G-6), appeal and appeal-decision (APL-1..3).
from __future__ import annotations

from typing import Annotated, Literal

from pydantic import Field, StrictInt, StrictStr

from claims_contract.models import Cents, ClaimId, Date, Law, Pos, Reason, Rec, Seq, Version


class Reject(Rec):
    schema_version: Version
    claim_id: ClaimId
    stage: Literal["intake", "coding", "edits", "adjudication", "audit"]
    law: Law
    reason: Reason


class Evidence(Rec):
    proof_of_receipt_date: Date | None = None
    coverage_correction: Date | None = None
    units_correction: Cents | None = None
    pos_correction: Pos | None = None
    note: Annotated[StrictStr, Field(min_length=1)] | None = None


class AppealRef(Rec):
    schema_version: Version
    appeal_id: Annotated[StrictStr, Field(pattern=r"^APL-\d{4}-\d{4}$")]
    claim_id: ClaimId
    line: Seq


class Appeal(AppealRef):
    decision_date: Date
    filed_date: Date
    evidence: Evidence


class AppealDecision(AppealRef):
    outcome: Literal["upheld", "overturned", "dismissed"]
    law: Law
    reason: Reason
    net_cents: StrictInt


SCHEMAS = (Reject, Appeal, AppealDecision)
