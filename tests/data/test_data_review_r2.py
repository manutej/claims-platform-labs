"""RED tests for the adversarial data review, round 2 (spec/DATA-REVIEW-R2.md, findings R2-1 to R2-6 and the learner-load
should-fix, cited as LOAD). Each test names its R2 id.

Every test first asserts that the data it reads exists, so a missing file fails as an assertion, never as an import
or collection error. Tests read committed data only and edit nothing. The frequency and pairing rules apply to clean
claims; edge cases are exempt by their label case because the frequency laws are about routine care.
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
SCENARIOS: Final[Path] = PLAN / "scenarios.csv"

JsonObj = dict[str, Any]

# R2-1: lower-limb diagnoses only, for crutches (E0114) and every walking aid (E0100, E0105).
#   S7x  injuries to the hip and thigh (S70 to S79)
#   S8x  injuries to the knee and lower leg, including the ankle (S80 to S89)
#   S9x  injuries to the ankle and foot (S90 to S99)
#   M16, M17  osteoarthritis of the hip and knee
#   M2555, M2556, M2557  pain in the hip, knee, and ankle and joints of the foot
# M2550 (unspecified joint pain) and M5450 (low back pain) are not lower-limb codes.
LOWER_LIMB: Final[re.Pattern[str]] = re.compile(r"S[789]\d|M1[67]|M255[567]")
WALKING_AIDS: Final[frozenset[str]] = frozenset({"E0100", "E0105", "E0114"})

# R2-2: the frequency laws. Screening = G0121 (colonoscopy), G0101 and Q0091 (pelvic, breast and pap), plus every
# fictional procedure whose description says "screening" (read from procedures_fictional.csv in the test).
COLONOSCOPY_AND_OTHER_SCREENING_BASE: Final[frozenset[str]] = frozenset({"G0121", "G0101", "Q0091"})
WELLNESS_FIRST: Final[str] = "G0438"
WELLNESS_YEARLY: Final[str] = "G0439"
PROSTATE: Final[frozenset[str]] = frozenset({"G0102", "G0103"})
YEAR_DAYS: Final[int] = 365

# R2-3: pelvic and breast exam (G0101) and screening mammogram (Z1231) do not share a claim or a scenario row.
PELVIC_EXAM: Final[str] = "G0101"
SCREENING_MAMMOGRAM: Final[str] = "Z1231"

# R2-4: Q0092 (x-ray set-up brought to the patient) is not in a hospital or ED place of service and is not paired
# with a concussion (S060*, ICD-10-CM S06.0 concussion).
PORTABLE_XRAY: Final[str] = "Q0092"
HOSPITAL_POS: Final[frozenset[str]] = frozenset({"21", "22", "23"})
CONCUSSION_PREFIX: Final[str] = "S060"

# R2-5: routine pneumococcal vaccination starts at 50 unless a risk condition is on the row or the claim.
PNEUMOCOCCAL: Final[str] = "G0009"
PNEUMOCOCCAL_MIN_AGE: Final[int] = 50
RISK_DX: Final[re.Pattern[str]] = re.compile(r"E1[01]|J4[45]|I50|N18|C\d\d")  # diabetes, COPD or asthma, heart failure, CKD, cancer

# R2-6: cane scenarios from 40 unless the diagnosis is an injury (S-codes, ICD-10-CM chapter XIX).
CANE_PROCEDURES: Final[frozenset[str]] = frozenset({"E0100", "E0105"})
CANE_MIN_AGE_WITHOUT_INJURY: Final[int] = 40
INJURY_DX: Final[re.Pattern[str]] = re.compile(r"S\d")

# LOAD: the learner reads one scenario row in a minute.
LOAD_MAX_ROWS: Final[int] = 40
LOAD_MAX_DX_PER_ROW: Final[int] = 8


def _jsonl(path: Path) -> list[JsonObj]:
    assert path.exists(), f"{path.relative_to(ROOT)} does not exist"
    out: list[JsonObj] = []
    for line in path.read_text(encoding="utf-8").splitlines():
        if line.strip():
            record = json.loads(line)
            assert isinstance(record, dict), f"{path.name}: every line must be a JSON object"
            out.append(record)
    return out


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


def _member_of(claim: JsonObj) -> str:
    return str(claim["contained"][0]["identifier"][0]["value"])


def _raw_dx_of(claim: JsonObj) -> list[str]:
    """Diagnosis text in sequence order, exactly as the file holds it (W3-F-3: a claim may write it dotted or in lower case)."""
    return [str(d["diagnosisCodeableConcept"]["coding"][0]["code"]) for d in claim["diagnosis"]]


def _dx_of(claim: JsonObj) -> list[str]:
    """Diagnosis codes in sequence order, canonical: COD-1 trims, upper-cases and removes one dot (W3-F-3)."""
    return [raw.strip().upper().replace(".", "", 1) for raw in _raw_dx_of(claim)]


def _lines_of(claim: JsonObj) -> list[tuple[str, dt.date, str]]:
    """(procedure, service date, place of service) for each item, in file order."""
    return [
        (
            str(item["productOrService"]["coding"][0]["code"]),
            dt.date.fromisoformat(str(item["servicedDate"])),
            str(item["locationCodeableConcept"]["coding"][0]["code"]),
        )
        for item in claim["item"]
    ]


def _age_on(dob: str, on: dt.date) -> int:
    born = dt.date.fromisoformat(dob)
    return on.year - born.year - ((on.month, on.day) < (born.month, born.day))


def _screening_codes() -> frozenset[str]:
    procs = _csv(PLAN / "procedures_fictional.csv")
    return COLONOSCOPY_AND_OTHER_SCREENING_BASE | {
        r["code"] for r in procs if "screening" in r["description"]
    }


def _too_close(dates: list[tuple[dt.date, str]]) -> list[str]:
    """Pairs of consecutive occurrences fewer than 365 days apart."""
    ordered = sorted(dates)
    return [
        f"{ordered[i][1]} and {ordered[i + 1][1]} ({(ordered[i + 1][0] - ordered[i][0]).days} days apart)"
        for i in range(len(ordered) - 1)
        if (ordered[i + 1][0] - ordered[i][0]).days < YEAR_DAYS
    ]


def _clean_occurrences(codes: frozenset[str]) -> dict[str, list[tuple[dt.date, str, str]]]:
    """Per member: (service date, procedure, claim id) for each clean-claim line whose procedure is in codes."""
    claims = _claims()
    out: dict[str, list[tuple[dt.date, str, str]]] = defaultdict(list)
    for cid in _clean_ids():
        claim = claims[cid]
        mid = _member_of(claim)
        for proc, dos, _pos in _lines_of(claim):
            if proc in codes:
                out[mid].append((dos, proc, cid))
    return out


# ---------------------------------------------------------------- R2-1 lower-limb diagnoses for walking aids


def test_r2_1_scenario_walking_aid_rows_allow_lower_limb_diagnoses_only() -> None:
    """R2-1: every dx_codes entry on a crutches or cane row is an S7x, S8x, S9x, M16, M17 or M2555 to M2557 code.

    Today the crutches row lists S52501A, S42001A, S62101A and S6000XA (wrist, clavicle, hand, finger).
    """
    rows = [r for r in _csv(SCENARIOS) if r["procedure_code"] in WALKING_AIDS]
    assert rows, "scenarios.csv has no walking-aid rows to check"
    problems = [
        f"{r['scenario_id']} ({r['procedure_code']}) allows {dx}"
        for r in rows
        for dx in r["dx_codes"].split("|")
        if not LOWER_LIMB.match(dx)
    ]
    assert not problems, f"R2-1: {len(problems)} non-lower-limb codes on walking-aid rows:\n" + "\n".join(problems)


def test_r2_1_clean_walking_aid_claims_carry_lower_limb_diagnoses_only() -> None:
    """R2-1: a clean claim with E0100, E0105 or E0114 has only lower-limb diagnoses.

    Today 000029 (S6000XA), 000052 (S42001A), 000113 (S42001A) and 000158 (S6000XA) break it, and the cane
    claims 000079 and 000102 carry M2550 only.
    """
    claims = _claims()
    problems: list[str] = []
    for cid in _clean_ids():
        claim = claims[cid]
        aids = sorted({proc for proc, _dos, _pos in _lines_of(claim)} & WALKING_AIDS)
        if not aids:
            continue
        bad = [dx for dx in _dx_of(claim) if not LOWER_LIMB.match(dx)]
        if bad:
            problems.append(f"{cid} {aids} with {bad}")
    assert not problems, f"R2-1: {len(problems)} clean walking-aid claims carry non-lower-limb codes:\n" + "\n".join(problems)


# ---------------------------------------------------------------- R2-2 per-member frequency


def test_r2_2_g0438_is_billed_at_most_once_per_member() -> None:
    """R2-2: on clean claims, G0438 (first wellness visit) appears at most once per member in the fixture set.

    Today member ZZM000000008 has it on 000224 and 000225, and ZZM000000033 on 000055 and 000127.
    """
    occurrences = _clean_occurrences(frozenset({WELLNESS_FIRST}))
    problems = [
        f"{mid}: {[cid for _d, _p, cid in lst]}" for mid, lst in sorted(occurrences.items()) if len(lst) > 1
    ]
    assert not problems, f"R2-2: G0438 more than once for {len(problems)} members:\n" + "\n".join(problems)


def test_r2_2_wellness_visits_are_at_most_once_in_any_365_days() -> None:
    """R2-2: on clean claims, G0438 and G0439 together appear at most once in any 365 days per member.

    Today member ZZM000000033 has four wellness visits in six months (000055, 000089, 000105, 000127).
    """
    occurrences = _clean_occurrences(frozenset({WELLNESS_FIRST, WELLNESS_YEARLY}))
    problems = [
        f"{mid}: {pair}"
        for mid, lst in sorted(occurrences.items())
        for pair in _too_close([(d, cid) for d, _p, cid in lst])
    ]
    assert not problems, "R2-2: wellness visits closer than 365 days:\n" + "\n".join(problems)


def test_r2_2_yearly_wellness_visit_never_precedes_the_first_visit() -> None:
    """R2-2: no clean claim bills G0439 for a member before that member's first G0438.

    Today ZZM000000018 has G0439 on 000078 (2026-05-09) and its first G0438 on 000147 (2026-10-10).
    """
    occurrences = _clean_occurrences(frozenset({WELLNESS_FIRST, WELLNESS_YEARLY}))
    problems: list[str] = []
    for mid, lst in sorted(occurrences.items()):
        firsts = [d for d, p, _cid in lst if p == WELLNESS_FIRST]
        yearly = [(d, cid) for d, p, cid in lst if p == WELLNESS_YEARLY]
        if firsts and yearly and min(d for d, _cid in yearly) < min(firsts):
            problems.append(f"{mid}: G0439 before the first G0438")
    assert not problems, "R2-2: yearly visit before the first visit:\n" + "\n".join(problems)


def test_r2_2_colonoscopy_and_other_screening_are_at_most_once_per_365_days() -> None:
    """R2-2: on clean claims, G0121 (colonoscopy), G0101, Q0091 and every fictional screening code appear at most
    once in any 365 days per member.

    Today 14 members have screening lines closer than a year apart, for example ZZM000000042 (three pairs).
    """
    occurrences = _clean_occurrences(_screening_codes())
    problems = [
        f"{mid}: {pair}"
        for mid, lst in sorted(occurrences.items())
        for pair in _too_close([(d, f"{p} {cid}") for d, p, cid in lst])
    ]
    assert not problems, f"R2-2: screening repeated inside 365 days ({len(problems)}):\n" + "\n".join(problems)


def test_r2_2_prostate_screening_is_at_most_once_per_365_days() -> None:
    """R2-2: on clean claims, G0102 and G0103 together appear at most once in any 365 days per member.

    Today ZZM000000018 has three pairs inside a year, among them an exam and a PSA on 2026-11-20.
    """
    occurrences = _clean_occurrences(PROSTATE)
    problems = [
        f"{mid}: {pair}"
        for mid, lst in sorted(occurrences.items())
        for pair in _too_close([(d, f"{p} {cid}") for d, p, cid in lst])
    ]
    assert not problems, "R2-2: prostate screening repeated inside 365 days:\n" + "\n".join(problems)


# ---------------------------------------------------------------- R2-3 G0101 never pairs with Z1231


def test_r2_3_scenario_pelvic_exam_row_does_not_list_the_mammogram_code() -> None:
    """R2-3: no scenario row for G0101 lists Z1231 (screening mammogram) as a diagnosis.

    Today the pelvic-breast-exam row is G0101 with Z124|Z1231.
    """
    assert SCENARIOS.exists(), f"{SCENARIOS.relative_to(ROOT)} does not exist"
    problems = [
        r["scenario_id"]
        for r in _csv(SCENARIOS)
        if r["procedure_code"] == PELVIC_EXAM and SCREENING_MAMMOGRAM in r["dx_codes"].split("|")
    ]
    assert not problems, f"R2-3: G0101 rows list Z1231: {problems}"


def test_r2_3_clean_claims_never_pair_pelvic_exam_with_the_mammogram_code() -> None:
    """R2-3: no clean claim carries both G0101 and Z1231. Today 000056 and 000104 do."""
    claims = _claims()
    problems = [
        cid
        for cid in _clean_ids()
        if PELVIC_EXAM in {p for p, _d, _pos in _lines_of(claims[cid])}
        and SCREENING_MAMMOGRAM in _dx_of(claims[cid])
    ]
    assert not problems, f"R2-3: G0101 with Z1231 on {problems}"


# ---------------------------------------------------------------- R2-4 Q0092 place of service and concussion


def test_r2_4_scenario_portable_xray_rows_are_not_hospital_pos_or_concussion() -> None:
    """R2-4: every Q0092 row has no POS 21, 22 or 23 and no S060* diagnosis.

    Today the two portable-xray rows list POS 12|21|22 and include S060X0A.
    """
    assert SCENARIOS.exists(), f"{SCENARIOS.relative_to(ROOT)} does not exist"
    rows = [r for r in _csv(SCENARIOS) if r["procedure_code"] == PORTABLE_XRAY]
    assert rows, "scenarios.csv has no Q0092 rows to check"
    problems: list[str] = []
    for r in rows:
        hospital = sorted(HOSPITAL_POS & set(r["pos_codes"].split("|")))
        if hospital:
            problems.append(f"{r['scenario_id']} allows POS {hospital}")
        concussion = [dx for dx in r["dx_codes"].split("|") if dx.startswith(CONCUSSION_PREFIX)]
        if concussion:
            problems.append(f"{r['scenario_id']} allows {concussion}")
    assert not problems, "R2-4 Q0092 scenario rows:\n" + "\n".join(problems)


def test_r2_4_clean_claims_keep_q0092_out_of_hospital_pos_and_concussion() -> None:
    """R2-4: a clean claim with Q0092 has no POS 21, 22 or 23 on that line and no S060* diagnosis.

    Today 000018, 000064, 000115, 000125 and 000135 break it.
    """
    claims = _claims()
    problems: list[str] = []
    for cid in _clean_ids():
        claim = claims[cid]
        pos_bad = any(pos in HOSPITAL_POS for proc, _d, pos in _lines_of(claim) if proc == PORTABLE_XRAY)
        concussion = [dx for dx in _dx_of(claim) if dx.startswith(CONCUSSION_PREFIX)]
        if PORTABLE_XRAY in {p for p, _d, _pos in _lines_of(claim)} and (pos_bad or concussion):
            problems.append(f"{cid} Q0092 POS-hospital={pos_bad} concussion={concussion}")
    assert not problems, "R2-4 Q0092 on clean claims:\n" + "\n".join(problems)


# ---------------------------------------------------------------- R2-5 pneumococcal age


def test_r2_5_pneumococcal_rows_start_at_50_unless_a_risk_condition_is_listed() -> None:
    """R2-5: a G0009 scenario row with min_age below 50 lists at least one risk diagnosis (diabetes, COPD or
    asthma, heart failure, CKD, cancer). Today the pneumonia-shot row is min_age 19 with Z23 only.
    """
    assert SCENARIOS.exists(), f"{SCENARIOS.relative_to(ROOT)} does not exist"
    rows = [r for r in _csv(SCENARIOS) if r["procedure_code"] == PNEUMOCOCCAL]
    assert rows, "scenarios.csv has no G0009 rows to check"
    problems = [
        f"{r['scenario_id']} min_age {r['min_age']} with {r['dx_codes']}"
        for r in rows
        if int(r["min_age"]) < PNEUMOCOCCAL_MIN_AGE
        and not any(RISK_DX.match(dx) for dx in r["dx_codes"].split("|"))
    ]
    assert not problems, "R2-5 pneumococcal rows under 50 without a risk condition:\n" + "\n".join(problems)


def test_r2_5_clean_pneumococcal_claims_under_50_carry_a_risk_condition() -> None:
    """R2-5: a clean claim with G0009 for a member under 50 on the service date has a risk diagnosis.
    Today 000192 (age 43) and 000196 (age 23) carry Z23 only.
    """
    claims = _claims()
    members = _members()
    problems: list[str] = []
    for cid in _clean_ids():
        claim = claims[cid]
        lines = _lines_of(claim)
        if PNEUMOCOCCAL not in {p for p, _d, _pos in lines}:
            continue
        age = _age_on(str(members[_member_of(claim)]["dob"]), lines[0][1])
        if age < PNEUMOCOCCAL_MIN_AGE and not any(RISK_DX.match(dx) for dx in _dx_of(claim)):
            problems.append(f"{cid} age {age} with {_dx_of(claim)}")
    assert not problems, "R2-5 pneumococcal claims under 50 without a risk condition:\n" + "\n".join(problems)


# ---------------------------------------------------------------- R2-6 cane age and injury


def test_r2_6_cane_rows_under_40_list_only_injury_diagnoses() -> None:
    """R2-6: a cane (E0100 or E0105) scenario row with min_age below 40 lists only S-code injury diagnoses.

    Today the walking-cane rows start at 18 and list M2550, M5450 and injuries together.
    """
    assert SCENARIOS.exists(), f"{SCENARIOS.relative_to(ROOT)} does not exist"
    problems: list[str] = []
    for r in _csv(SCENARIOS):
        if r["procedure_code"] not in CANE_PROCEDURES or int(r["min_age"]) >= CANE_MIN_AGE_WITHOUT_INJURY:
            continue
        non_injury = [dx for dx in r["dx_codes"].split("|") if not INJURY_DX.match(dx)]
        if non_injury:
            problems.append(f"{r['scenario_id']} ({r['procedure_code']}) min_age {r['min_age']} lists {non_injury}")
    assert not problems, "R2-6 cane rows under 40 without an injury:\n" + "\n".join(problems)


def test_r2_6_clean_cane_claims_under_40_carry_an_injury() -> None:
    """R2-6: a clean claim with E0100 or E0105 for a member under 40 on the service date has an S-code diagnosis.
    Today 000079 (age 23) and 000102 (age 23) carry M2550 only.
    """
    claims = _claims()
    members = _members()
    problems: list[str] = []
    for cid in _clean_ids():
        claim = claims[cid]
        lines = _lines_of(claim)
        if not {p for p, _d, _pos in lines} & CANE_PROCEDURES:
            continue
        age = _age_on(str(members[_member_of(claim)]["dob"]), lines[0][1])
        if age < CANE_MIN_AGE_WITHOUT_INJURY and not any(INJURY_DX.match(dx) for dx in _dx_of(claim)):
            problems.append(f"{cid} age {age} with {_dx_of(claim)}")
    assert not problems, "R2-6 clean cane claims under 40 without an injury:\n" + "\n".join(problems)


# ---------------------------------------------------------------- LOAD learner load (R2 section 4)


def test_load_scenario_table_has_a_story_column() -> None:
    """LOAD: every scenario has a plain-sentence story a learner reads without a code lookup.

    Ruling 2026-12-09 (orchestrator): the R1 suite pins scenarios.csv to 7 columns, so stories live in
    data/plan/scenario_stories.csv keyed by scenario_id. The intent (a story per scenario) is unchanged.
    """
    stories_path = SCENARIOS.with_name("scenario_stories.csv")
    assert stories_path.exists(), f"{stories_path.relative_to(ROOT)} does not exist"
    stories = {r["scenario_id"]: r["story"] for r in _csv(stories_path)}
    ids = {r["scenario_id"] for r in _csv(SCENARIOS)}
    missing = sorted(i for i in ids if len(stories.get(i, "").split()) < 5)
    assert not missing, f"LOAD: scenarios without a story of 5+ words: {missing}"


def test_load_scenario_table_has_at_most_40_rows() -> None:
    """LOAD: at most 40 scenarios (distinct scenario_id). Ruling 2026-12-09 (orchestrator): R1 requires one
    procedure code per row and a row for each of the 55 fee codes, so the learner-facing unit is the scenario,
    not the row. Today (before R2) there were 27 ids over 96 rows."""
    ids = {r["scenario_id"] for r in _csv(SCENARIOS)}
    assert len(ids) <= LOAD_MAX_ROWS, f"LOAD: scenarios.csv has {len(ids)} scenarios; the limit is {LOAD_MAX_ROWS}"


def test_load_no_scenario_row_lists_more_than_8_diagnosis_codes() -> None:
    """LOAD: no scenario row lists more than 8 dx_codes. Today rows list up to 33."""
    problems = [
        f"{r['scenario_id']} ({r['procedure_code']}) lists {len(r['dx_codes'].split('|'))}"
        for r in _csv(SCENARIOS)
        if len(r["dx_codes"].split("|")) > LOAD_MAX_DX_PER_ROW
    ]
    assert not problems, f"LOAD: {len(problems)} rows list more than {LOAD_MAX_DX_PER_ROW} diagnosis codes:\n" + "\n".join(problems[:10])
