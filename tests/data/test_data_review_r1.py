"""RED tests for the adversarial data review, round 1 (spec/DATA-REVIEW-R1.md, findings F-1 to F-9).

Each test names the finding it enforces. Every test first asserts that the data it reads exists, so a missing file
fails as an assertion (Path.exists), never as an import or collection error. The tests read committed data only and
edit nothing. Several are expected to stay red until the generator and the example files are fixed.
"""

from __future__ import annotations

import csv
import datetime as dt
import json
import re
from collections import defaultdict
from pathlib import Path
from typing import Any, Final

ROOT: Final[Path] = Path(__file__).resolve().parents[2]
PLAN: Final[Path] = ROOT / "data" / "plan"
FIXTURES: Final[Path] = ROOT / "data" / "fixtures"
CONTRACT_EXAMPLES: Final[Path] = ROOT / "contracts" / "examples"
ACCEPTANCE_FIXTURES: Final[Path] = ROOT / "acceptance" / "fixtures"
SCENARIOS: Final[Path] = PLAN / "scenarios.csv"
SCENARIO_HEADER: Final[list[str]] = [
    "scenario_id",
    "procedure_code",
    "dx_codes",
    "min_age",
    "max_age",
    "sex",
    "pos_codes",
]

JsonObj = dict[str, Any]

# F-2: the sex-specific services, as the review names them. Codes on either side must never meet on one claim.
FEMALE_ONLY_CODES: Final[frozenset[str]] = frozenset({"Q0091", "G0101", "Z124", "Z1231"})
MALE_ONLY_CODES: Final[frozenset[str]] = frozenset({"G0102", "G0103", "Z125"})

# F-3: diagnosis families a member under 12 cannot carry (type 2 diabetes, COPD, atrial fibrillation,
# chronic pain, depression). Prefixes, so E11x, J44x, I48x, G89x and F32x are all caught.
ADULT_CHRONIC_DX_PREFIXES: Final[tuple[str, ...]] = ("E11", "J44", "I10", "I48", "G89", "F32")
PEDIATRIC_AGE_LIMIT: Final[int] = 12

# F-4: vision frames need an eye diagnosis (ICD-10-CM chapter VII, H00 to H59).
EYE_DX: Final[re.Pattern[str]] = re.compile(r"H[0-5][0-9]")
# F-4: poisoning (T36 to T65) or head injury (S06, S09) with mobility, surgical or opioid supply.
POISONING_OR_HEAD_INJURY_DX: Final[re.Pattern[str]] = re.compile(r"T(3[6-9]|[45][0-9]|6[0-5])|S0[69]")
MOBILITY_SURGICAL_OPIOID: Final[frozenset[str]] = frozenset(
    {"E0100", "E0105", "E0114", "L1830", "A4550", "J2270"}  # cane, crutches, knee immobilizer, tray, morphine
)

# F-5: place-of-service rules, as the review names them.
TELEHEALTH_POS: Final[frozenset[str]] = frozenset({"02", "10"})
HOSPITAL_POS: Final[frozenset[str]] = frozenset({"21", "22", "23"})
VACCINE_ADMIN: Final[frozenset[str]] = frozenset({"G0008", "G0009"})
SCREENING_OR_COLLECTION: Final[frozenset[str]] = frozenset({"G0121", "G0102", "G0103", "Q0091"})
DME_OR_FRAMES: Final[frozenset[str]] = frozenset({"V2020", "E0100", "E0105", "E0114", "L1830"})

# F-8: plantar fibromatosis (M722) is an adult condition; the review found it on an infant.
INFANT_AGE_LIMIT: Final[int] = 1

# F-9: Medicare annual wellness codes, which the CMS definition restricts to age 65 and over.
WELLNESS_CODES: Final[frozenset[str]] = frozenset({"G0438", "G0439"})
MEDICARE_AGE: Final[int] = 65


def _jsonl(path: Path) -> list[JsonObj]:
    assert path.exists(), f"{path.relative_to(ROOT)} does not exist"
    out: list[JsonObj] = []
    for line in path.read_text(encoding="utf-8").splitlines():
        if line.strip():
            record = json.loads(line)
            assert isinstance(record, dict), f"{path.name}: every line must be a JSON object"
            out.append(record)
    return out


def _json(path: Path) -> JsonObj:
    assert path.exists(), f"{path.relative_to(ROOT)} does not exist"
    record = json.loads(path.read_text(encoding="utf-8"))
    assert isinstance(record, dict), f"{path.name} must be a JSON object"
    return record


def _csv(path: Path) -> list[dict[str, str]]:
    assert path.exists(), f"{path.relative_to(ROOT)} does not exist"
    lines = [ln for ln in path.read_text(encoding="utf-8").splitlines() if not ln.startswith("#")]
    rows: list[dict[str, str]] = []
    for raw in csv.DictReader(lines):
        rows.append({k: (v or "") for k, v in raw.items() if k is not None})
    return rows


def _claims() -> dict[str, JsonObj]:
    return {str(c["id"]): c for c in _jsonl(FIXTURES / "claims.jsonl")}


def _members() -> dict[str, JsonObj]:
    return {str(m["member_id"]): m for m in _jsonl(PLAN / "members.jsonl")}


def _labels() -> dict[str, str]:
    return {str(x["claim_id"]): str(x["case"]) for x in _jsonl(FIXTURES / "labels.jsonl")}


def _clean_ids() -> list[str]:
    return [cid for cid, case in _labels().items() if case == "clean"]


def _example_files() -> list[Path]:
    assert CONTRACT_EXAMPLES.exists(), "contracts/examples does not exist"
    assert ACCEPTANCE_FIXTURES.exists(), "acceptance/fixtures does not exist"
    return sorted(CONTRACT_EXAMPLES.glob("*.json")) + sorted(ACCEPTANCE_FIXTURES.rglob("*.json"))


def _member_of(claim: JsonObj) -> tuple[str, str]:
    """(member_id, birthDate) from the contained Patient of a FHIR-shaped claim."""
    patient = claim["contained"][0]
    return str(patient["identifier"][0]["value"]), str(patient["birthDate"])


def _raw_dx_of(claim: JsonObj) -> list[str]:
    """Diagnosis text in sequence order, exactly as the file holds it (W3-F-3: a claim may write it dotted or in lower case)."""
    return [str(d["diagnosisCodeableConcept"]["coding"][0]["code"]) for d in claim["diagnosis"]]


def _dx_of(claim: JsonObj) -> list[str]:
    """Diagnosis codes in sequence order, canonical: COD-1 trims, upper-cases and removes one dot (W3-F-3)."""
    return [raw.strip().upper().replace(".", "", 1) for raw in _raw_dx_of(claim)]


def _lines_of(claim: JsonObj) -> list[tuple[str, str, str]]:
    """(procedure, servicedDate, place of service) for each item, in file order."""
    return [
        (
            str(item["productOrService"]["coding"][0]["code"]),
            str(item["servicedDate"]),
            str(item["locationCodeableConcept"]["coding"][0]["code"]),
        )
        for item in claim["item"]
    ]


def _age_on(dob: str, on: str) -> int:
    born = dt.date.fromisoformat(dob)
    day = dt.date.fromisoformat(on)
    return day.year - born.year - ((day.month, day.day) < (born.month, born.day))


def _clean_lines() -> list[tuple[str, str, str, str, int]]:
    """(claim_id, procedure, service date, place of service, member age) for each line of each clean claim."""
    claims = _claims()
    members = _members()
    out: list[tuple[str, str, str, str, int]] = []
    for cid in _clean_ids():
        claim = claims[cid]
        mid, _dob = _member_of(claim)
        dob = str(members[mid]["dob"])
        for proc, dos, pos in _lines_of(claim):
            out.append((cid, proc, dos, pos, _age_on(dob, dos)))
    return out


def _row_allows(row: dict[str, str], proc: str, dx: str, age: int, sex: str, pos: str) -> bool:
    if row["procedure_code"] != proc:
        return False
    if dx not in row["dx_codes"].split("|"):
        return False
    if not int(row["min_age"]) <= age <= int(row["max_age"]):
        return False
    if row["sex"] not in ("any", sex):
        return False
    return pos in row["pos_codes"].split("|")


# ---------------------------------------------------------------- F-1 consistency


def test_f1_example_members_exist_and_keep_one_dob_everywhere() -> None:
    """F-1: a member ID in contracts/examples or acceptance/fixtures has the DOB in members.jsonl.

    Today `ZZM000000042` is 2007-12-20 in members.jsonl:39 and 1961-03-04 in the examples.
    """
    members = _members()
    problems: list[str] = []
    for path in _example_files():
        obj = _json(path)
        member = obj.get("member")
        if not isinstance(member, dict):
            continue
        mid = str(member["member_id"])
        rec = members.get(mid)
        if rec is None:
            problems.append(f"{path.name}: {mid} is not in members.jsonl")
        elif str(rec["dob"]) != str(member["dob"]):
            problems.append(f"{path.name}: {mid} dob {member['dob']} but members.jsonl has {rec['dob']}")
    for cid, claim in _claims().items():
        mid, dob = _member_of(claim)
        rec = members.get(mid)
        if rec is None or str(rec["dob"]) != dob:
            problems.append(f"{cid}: embedded birthDate {dob} disagrees with members.jsonl for {mid}")
    assert not problems, "F-1 member mismatch:\n" + "\n".join(problems)


def test_f1_example_claims_match_the_fixture_claim_with_the_same_id() -> None:
    """F-1: a claim ID in an example with lines resolves to a fixture claim with the same diagnoses, lines and NPIs.

    Today CLM-2026-000131 is M7221 at ZZ202 in claims.jsonl:131 but S72001A at ZZ120 in the examples, and
    CLM-2026-000188 is A4550/ZZ150/Q0092 in the fixtures but ZZ120+ZZ121 with E11.65 in the examples.
    """
    claims = _claims()
    problems: list[str] = []
    for path in _example_files():
        obj = _json(path)
        if "lines" not in obj:
            continue
        cid = str(obj["claim_id"])
        claim = claims.get(cid)
        if claim is None:
            problems.append(f"{path.name}: {cid} is not in claims.jsonl")
            continue
        ex_dx = [str(d["raw"]) for d in obj["diagnoses"]]  # W3-F-3: the example writes the diagnoses as the fixture does, raw
        if ex_dx != _raw_dx_of(claim):
            problems.append(f"{path.name}: {cid} diagnoses {ex_dx} but fixture has {_raw_dx_of(claim)}")
        ex_lines = sorted((str(ln["procedure"]), str(ln["dos"]), str(ln["pos"])) for ln in obj["lines"])
        fx_lines = sorted(_lines_of(claim))
        if ex_lines != fx_lines:
            problems.append(f"{path.name}: {cid} lines {ex_lines} but fixture has {fx_lines}")
        fx_billing = str(claim["provider"]["identifier"]["value"])
        fx_rendering = str(claim["careTeam"][0]["provider"]["identifier"]["value"])
        if str(obj["billing_npi"]) != fx_billing:
            problems.append(f"{path.name}: {cid} billing NPI {obj['billing_npi']} but fixture has {fx_billing}")
        if str(obj["rendering_npi"]) != fx_rendering:
            problems.append(f"{path.name}: {cid} rendering NPI {obj['rendering_npi']} but fixture has {fx_rendering}")
    assert not problems, "F-1 claim mismatch:\n" + "\n".join(problems)


def test_f1_every_claim_reference_in_examples_and_appeals_resolves() -> None:
    """F-1: every claim ID in an example, and every appeal's claim reference, names a claim in claims.jsonl.

    Today appeal.01.json and appeal-decision.01.json cite CLM-2026-000245, and the file ends at 236.
    """
    claims = _claims()
    problems: list[str] = []
    for path in _example_files():
        obj = _json(path)
        if "claim_id" in obj and str(obj["claim_id"]) not in claims:
            problems.append(f"{path.name}: {obj['claim_id']} is not in claims.jsonl")
    for rec in _jsonl(FIXTURES / "appeals.jsonl"):
        if str(rec["claim_id"]) not in claims:
            problems.append(f"appeals.jsonl: {rec['appeal_id']} cites {rec['claim_id']}, not in claims.jsonl")
    assert not problems, "F-1 dangling reference:\n" + "\n".join(problems)


def test_f1_reject_examples_name_the_law_the_fixture_label_gives() -> None:
    """F-1: reject.01 and reject.02 must name the law the label of their claim gives.

    Today both claims (000207, 000211) are labelled clean in labels.jsonl, yet the examples reject them.
    """
    labels = _labels()
    problems: list[str] = []
    for path in sorted(CONTRACT_EXAMPLES.glob("reject.*.json")):
        obj = _json(path)
        cid = str(obj["claim_id"])
        if labels.get(cid) != str(obj["law"]):
            problems.append(f"{path.name}: rejects {cid} under {obj['law']}; labels.jsonl says {labels.get(cid)}")
    assert not problems, "F-1 reject disagrees with label:\n" + "\n".join(problems)


# ---------------------------------------------------------------- F-2 realism: scenario table and sex


def test_f2_scenario_table_exists_with_the_required_header() -> None:
    """F-2: the generator draws every clean line from data/plan/scenarios.csv, which has this header."""
    assert SCENARIOS.exists(), f"{SCENARIOS.relative_to(ROOT)} does not exist yet (F-2)"
    lines = [ln for ln in SCENARIOS.read_text(encoding="utf-8").splitlines() if not ln.startswith("#")]
    assert lines, "scenarios.csv has no header line"
    assert lines[0].split(",") == SCENARIO_HEADER, f"scenarios.csv header is {lines[0]!r}"


def test_f2_every_member_carries_a_sex_for_the_scenario_sex_column() -> None:
    """F-2 prerequisite: a scenario's sex column can only be checked against a member sex field.

    members.jsonl has no sex field on any of its members today.
    """
    members = _members()
    missing = sorted(mid for mid, rec in members.items() if rec.get("sex") not in ("F", "M"))
    assert not missing, f"F-2: {len(missing)} of {len(members)} members have no F or M sex in members.jsonl"


def test_f2_every_clean_line_is_allowed_by_one_scenario_row() -> None:
    """F-2: each clean line's (procedure, primary dx), member age, member sex and POS match one scenario row."""
    assert SCENARIOS.exists(), f"{SCENARIOS.relative_to(ROOT)} does not exist yet (F-2)"
    rows = _csv(SCENARIOS)
    claims = _claims()
    members = _members()
    failures: list[str] = []
    for cid in _clean_ids():
        claim = claims[cid]
        mid, _dob = _member_of(claim)
        sex = str(members[mid].get("sex", ""))
        dx = _dx_of(claim)[0]
        for proc, dos, pos in _lines_of(claim):
            age = _age_on(str(members[mid]["dob"]), dos)
            if not any(_row_allows(r, proc, dx, age, sex, pos) for r in rows):
                failures.append(f"{cid} {proc} dx {dx} age {age} sex {sex or '?'} POS {pos}")
    assert not failures, f"F-2: {len(failures)} clean lines have no scenario row:\n" + "\n".join(failures[:20])


def test_f2_sex_specific_services_never_share_a_claim_by_scenario_sex() -> None:
    """F-2: a procedure whose scenario rows say F never shares a claim with one whose rows say M."""
    assert SCENARIOS.exists(), f"{SCENARIOS.relative_to(ROOT)} does not exist yet (F-2)"
    sex_of: dict[str, set[str]] = defaultdict(set)
    for row in _csv(SCENARIOS):
        if row["sex"] in ("F", "M"):
            sex_of[row["procedure_code"]].add(row["sex"])
    problems: list[str] = []
    for cid, claim in _claims().items():
        sexes = {s for proc, _dos, _pos in _lines_of(claim) for s in sex_of.get(proc, set())}
        if len(sexes) > 1:
            problems.append(f"{cid} carries F and M services")
    assert not problems, "F-2 sex-specific services on one claim:\n" + "\n".join(problems)


def test_f2_female_and_male_screening_never_share_a_claim_on_today_data() -> None:
    """F-2 on today's files: 000143 has Q0091 with G0102; 000177 has G0101, Z1231 with G0102, G0103.

    Needs no scenario file, so it stays a fact about the claims themselves.
    """
    problems: list[str] = []
    for cid, claim in _claims().items():
        codes = {proc for proc, _dos, _pos in _lines_of(claim)} | set(_dx_of(claim))
        if codes & FEMALE_ONLY_CODES and codes & MALE_ONLY_CODES:
            problems.append(f"{cid} has {sorted(codes & FEMALE_ONLY_CODES)} and {sorted(codes & MALE_ONLY_CODES)}")
    assert not problems, "F-2 female and male screening on one claim:\n" + "\n".join(problems)


# ---------------------------------------------------------------- F-3 age and diagnosis


def test_f3_members_under_12_carry_no_adult_chronic_diagnosis() -> None:
    """F-3: a clean claim for a member under 12 on the service date has no E11x, J44x, I10, I48x, G89x or F32x.

    Today 000003 (age 0, E119), 000005 (age 8, E1165) and 000233 (age 0, J449, G8929) break this.
    """
    claims = _claims()
    members = _members()
    problems: list[str] = []
    for cid in _clean_ids():
        claim = claims[cid]
        mid, _dob = _member_of(claim)
        first_dos = _lines_of(claim)[0][1]
        age = _age_on(str(members[mid]["dob"]), first_dos)
        if age >= PEDIATRIC_AGE_LIMIT:
            continue
        bad = [dx for dx in _dx_of(claim) if dx.startswith(ADULT_CHRONIC_DX_PREFIXES)]
        if bad:
            problems.append(f"{cid} age {age} carries {bad}")
    assert not problems, "F-3 adult chronic diagnosis under 12:\n" + "\n".join(problems)


# ---------------------------------------------------------------- F-4 diagnosis against procedure


def test_f4_vision_frames_carry_an_eye_diagnosis() -> None:
    """F-4: every clean claim with V2020 (vision frames) has a diagnosis in H00 to H59.

    Today eight clean claims carry V2020 with urinary or respiratory diagnoses only.
    """
    problems: list[str] = []
    for cid in _clean_ids():
        claim = _claims()[cid]
        if "V2020" not in {proc for proc, _dos, _pos in _lines_of(claim)}:
            continue
        if not any(EYE_DX.match(dx) for dx in _dx_of(claim)):  # ruling: eye chapter H00-H59 by prefix (codes are 3-7 chars)
            problems.append(f"{cid} V2020 with {_dx_of(claim)}")
    assert not problems, "F-4 vision frames without an eye diagnosis:\n" + "\n".join(problems)


def test_f4_poisoning_and_head_injury_take_no_mobility_or_surgical_supply() -> None:
    """F-4: a clean claim with a poisoning (T36 to T65) or head-injury (S06, S09) diagnosis carries no cane,
    crutches, knee immobilizer, surgical tray or morphine line.

    Today eleven clean claims break this, among them 000008, 000066, 000141 and 000172.
    """
    problems: list[str] = []
    claims = _claims()
    for cid in _clean_ids():
        claim = claims[cid]
        injury = [dx for dx in _dx_of(claim) if POISONING_OR_HEAD_INJURY_DX.match(dx)]
        if not injury:
            continue
        supply = sorted({proc for proc, _dos, _pos in _lines_of(claim)} & MOBILITY_SURGICAL_OPIOID)
        if supply:
            problems.append(f"{cid} {injury} with {supply}")
    assert not problems, "F-4 injury with mobility, surgical or opioid supply:\n" + "\n".join(problems)


# ---------------------------------------------------------------- F-5 place of service


def test_f5_vaccine_administration_is_not_billed_at_telehealth_pos() -> None:
    """F-5: G0008 and G0009 never carry POS 02 or 10 on a clean claim.

    Today 000030, 000042, 000043, 000057, 000130, 000155, 000211, 000214 and 000235 do.
    """
    problems = [
        f"{cid} {proc} POS {pos}"
        for cid, proc, _dos, pos, _age in _clean_lines()
        if proc in VACCINE_ADMIN and pos in TELEHEALTH_POS
    ]
    assert not problems, "F-5 vaccine administration at telehealth POS:\n" + "\n".join(problems)


def test_f5_screening_and_collection_are_not_billed_at_pos_02() -> None:
    """F-5: G0121, G0102, G0103 and Q0091 never carry POS 02 on a clean claim.

    Today 000042, 000047, 000143, 000152, 000165 and 000177 do.
    """
    problems = [
        f"{cid} {proc} POS {pos}"
        for cid, proc, _dos, pos, _age in _clean_lines()
        if proc in SCREENING_OR_COLLECTION and pos == "02"
    ]
    assert not problems, "F-5 screening at POS 02:\n" + "\n".join(problems)


def test_f5_frames_and_dme_are_not_billed_in_hospital_pos() -> None:
    """F-5: V2020 and the DME codes E0100, E0105, E0114 and L1830 never carry POS 21, 22 or 23 on a clean claim.

    Today 000039, 000105, 000111, 000126 and 000232 carry V2020 there, and DME appears in that range too.
    """
    problems = [
        f"{cid} {proc} POS {pos}"
        for cid, proc, _dos, pos, _age in _clean_lines()
        if proc in DME_OR_FRAMES and pos in HOSPITAL_POS
    ]
    assert not problems, "F-5 frames or DME in hospital POS:\n" + "\n".join(problems)


# ---------------------------------------------------------------- F-6 fee values


def test_f6_no_fee_value_is_shared_by_more_than_three_codes() -> None:
    """F-6: no fee_cents value is shared by more than three distinct procedure codes.

    Why three: the review found about ten values that cycle across unrelated codes (2500 for G0008, A4310, V2020).
    Whether two codes are related cannot be read from the table, so every distinct code counts, and a code's
    nonfacility and facility rows count once. Counted over every row of fee_schedule.csv today, thirteen values
    exceed three, so the ceiling is three.
    """
    codes_by_fee: dict[str, set[str]] = defaultdict(set)
    for row in _csv(PLAN / "fee_schedule.csv"):
        codes_by_fee[row["fee_cents"]].add(row["code"])
    shared = {fee: sorted(codes) for fee, codes in sorted(codes_by_fee.items()) if len(codes) > 3}
    assert not shared, f"F-6: {len(shared)} fee values are shared by more than three codes: {shared}"


# ---------------------------------------------------------------- F-7 appeal dates


def test_f7_appeal_dates_run_claim_created_then_filed_then_decided() -> None:
    """F-7: for every appeal, claim created date <= decision_date <= filed_date.

    Ruling 2026-12-09: decision_date is the original claim decision; APL-1 counts the 180-day window from it to
    filing, so filing follows the decision. The review's defect (decided before the claim existed) stays caught.

    Today every decision_date is 2026-11-10, before the appeal was filed (APL-2027-0001 is filed 2026-11-24), and
    APL-2027-0009 is filed on 2026-11-18, before its claim (000196) was created on 2026-11-19.
    """
    claims = _claims()
    problems: list[str] = []
    for rec in _jsonl(FIXTURES / "appeals.jsonl"):
        cid = str(rec["claim_id"])
        created = str(claims[cid]["created"]) if cid in claims else "missing"
        filed = str(rec["filed_date"])
        decided = str(rec["decision_date"])
        if not (created <= decided <= filed):
            problems.append(f"{rec['appeal_id']} on {cid}: created {created}, filed {filed}, decided {decided}")
    assert not problems, "F-7 appeal dates out of order:\n" + "\n".join(problems)


# ---------------------------------------------------------------- F-8 young members


def test_f8_plantar_fibromatosis_is_not_billed_for_an_infant() -> None:
    """F-8: no M722 diagnosis on a member under one year old on the service date.

    Today 000139 (COD-3, member ZZM000000001, age 0) does.
    """
    claims = _claims()
    members = _members()
    problems: list[str] = []
    for cid, claim in claims.items():
        if "M722" not in _dx_of(claim):
            continue
        mid, _dob = _member_of(claim)
        age = _age_on(str(members[mid]["dob"]), _lines_of(claim)[0][1])
        if age < INFANT_AGE_LIMIT:
            problems.append(f"{cid} member {mid} age {age} carries M722")
    assert not problems, "F-8 M722 on an infant:\n" + "\n".join(problems)


# ---------------------------------------------------------------- F-9 wellness age


def test_f9_medicare_wellness_codes_only_at_65_and_over() -> None:
    """F-9: G0438 and G0439 appear only on a member aged 65 or over on the service date.

    Today six clean claims (000067, 000078, 000081, 000185, 000219, 000229) bill them at ages 45 to 62.
    """
    problems: list[str] = []
    claims = _claims()
    members = _members()
    for cid, claim in claims.items():
        mid, _dob = _member_of(claim)
        for proc, dos, _pos in _lines_of(claim):
            if proc not in WELLNESS_CODES:
                continue
            age = _age_on(str(members[mid]["dob"]), dos)
            if age < MEDICARE_AGE:
                problems.append(f"{cid} {proc} at age {age}")
    assert not problems, "F-9 Medicare wellness code under 65:\n" + "\n".join(problems)
