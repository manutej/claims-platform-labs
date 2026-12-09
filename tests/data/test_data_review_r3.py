"""RED tests for the adversarial data review, round 3 (spec/DATA-REVIEW-R3.md, findings R3-1 to R3-7, R3-12, R3-14).

Each test names its R3 id. Every test first asserts that the data it reads exists, so a missing file fails as an
assertion, never as an import or collection error. Tests read committed data only and edit nothing.

Not tested, deliberately:
- R3-8, R3-9, R3-10, R3-13, R3-16, R3-17: low, note, or prose-only items the review itself marks as no change required.
- R3-11: edge cases outside the scenario table, which the review says are deliberate (the coordinator's ruling).
- R3-15 (spec count) and R3-18 (README and labels pointer): not in the round's list of checkable rules.

The frequency and pairing rules apply to clean claims. Edge cases are exempt by their label case.
"""

from __future__ import annotations

import csv
import datetime as dt
import json
from collections import defaultdict
from pathlib import Path
from typing import Any, Final

ROOT: Final[Path] = Path(__file__).resolve().parents[2]
PLAN: Final[Path] = ROOT / "data" / "plan"
FIXTURES: Final[Path] = ROOT / "data" / "fixtures"
SCENARIOS: Final[Path] = PLAN / "scenarios.csv"
LICENSES: Final[Path] = ROOT / "data" / "LICENSES.md"

JsonObj = dict[str, Any]
YEAR_DAYS: Final[int] = 365

# R3-1: vaccines given once per member per 365 days on clean claims.
VACCINES_ONCE_PER_YEAR: Final[frozenset[str]] = frozenset({"G0008", "G0009"})

# R3-2: one walking aid per claim.
WALKING_AIDS: Final[frozenset[str]] = frozenset({"E0100", "E0105", "E0114"})

# R3-3: the yearly wellness code and its first-visit precedent. The review's reading: a G0439 needs an earlier G0438
# for the member, or the member is over 65 (66 or more) on the first wellness visit. Scenario row: min_age 66.
WELLNESS_FIRST: Final[str] = "G0438"
WELLNESS_YEARLY: Final[str] = "G0439"
YEARLY_MIN_AGE: Final[int] = 66

# R3-4: frames purchase (V2020) once per member per 365 days.
FRAMES: Final[str] = "V2020"

# R3-5: office visits and screenings are one unit. Categories come from the descriptions in procedures_fictional.csv.
OFFICE_OR_SCREENING_WORDS: Final[tuple[str, ...]] = ("office procedure", "screening service")

# R3-6: the catheter insertion tray (A4310) is for retention of urine (R339), with N390 allowed alongside.
CATHETER_TRAY: Final[str] = "A4310"
RETENTION: Final[str] = "R339"
CYSTITIS_PREFIX: Final[str] = "N30"

# R3-7: the B12 injection (J3420) needs a B12 diagnosis: E538 (other B-group deficiency, includes B12) or D519
# (B12 deficiency anemia). D649 (anemia, unspecified) on its own does not count.
B12_SHOT: Final[str] = "J3420"
B12_DX: Final[frozenset[str]] = frozenset({"E538", "D519"})
UNSPECIFIED_ANEMIA: Final[str] = "D649"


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


def _lines_of(claim: JsonObj) -> list[tuple[str, dt.date, str, int]]:
    """(procedure, service date, place of service, units) for each item, in file order."""
    return [
        (
            str(item["productOrService"]["coding"][0]["code"]),
            dt.date.fromisoformat(str(item["servicedDate"])),
            str(item["locationCodeableConcept"]["coding"][0]["code"]),
            int(item["quantity"]["value"]),
        )
        for item in claim["item"]
    ]


def _age_on(dob: str, on: dt.date) -> int:
    born = dt.date.fromisoformat(dob)
    return on.year - born.year - ((on.month, on.day) < (born.month, born.day))


def _clean_occurrences(codes: frozenset[str]) -> dict[str, dict[str, list[tuple[dt.date, str]]]]:
    """Per member, per procedure: (service date, claim id) for each clean-claim line in codes."""
    claims = _claims()
    out: dict[str, dict[str, list[tuple[dt.date, str]]]] = defaultdict(lambda: defaultdict(list))
    for cid in _clean_ids():
        claim = claims[cid]
        mid = _member_of(claim)
        for proc, dos, _pos, _units in _lines_of(claim):
            if proc in codes:
                out[mid][proc].append((dos, cid))
    return out


def _too_close(dates: list[tuple[dt.date, str]], label: str) -> list[str]:
    """Consecutive occurrences fewer than 365 days apart."""
    ordered = sorted(dates)
    return [
        f"{label}: {ordered[i][1]} and {ordered[i + 1][1]} ({(ordered[i + 1][0] - ordered[i][0]).days} days apart)"
        for i in range(len(ordered) - 1)
        if (ordered[i + 1][0] - ordered[i][0]).days < YEAR_DAYS
    ]


# ---------------------------------------------------------------- R3-1 vaccines once per year


def test_r3_1_g0008_and_g0009_are_at_most_once_per_member_per_365_days() -> None:
    """R3-1: on clean claims, a member has at most one G0008 (flu) and one G0009 (pneumococcal) in any 365 days.

    Today member ZZM000000010 (age 90) has G0009 on 000169 (2026-11-03) and 000218 (2026-11-08), two providers.
    """
    occurrences = _clean_occurrences(VACCINES_ONCE_PER_YEAR)
    problems: list[str] = []
    for mid in sorted(occurrences):
        for proc in sorted(occurrences[mid]):
            problems += _too_close(occurrences[mid][proc], f"{mid} {proc}")
    assert not problems, f"R3-1: vaccine repeated inside 365 days ({len(problems)}):\n" + "\n".join(problems)


# ---------------------------------------------------------------- R3-2 one walking aid per claim


def test_r3_2_a_clean_claim_bills_at_most_one_walking_aid() -> None:
    """R3-2: no clean claim carries two of E0100, E0105, E0114. Today 000066, 000157, 000177 and 000202 do.

    A supplier is paid for one aid; the generator rule is one walking-aid code per claim.
    """
    claims = _claims()
    problems: list[str] = []
    for cid in _clean_ids():
        aids = sorted({proc for proc, _d, _pos, _u in _lines_of(claims[cid])} & WALKING_AIDS)
        if len(aids) > 1:
            problems.append(f"{cid} bills {aids}")
    assert not problems, f"R3-2: {len(problems)} clean claims bill two walking aids:\n" + "\n".join(problems)


# ---------------------------------------------------------------- R3-3 yearly wellness needs a first visit or age 66


def test_r3_3_yearly_wellness_needs_an_earlier_first_visit_or_age_over_65() -> None:
    """R3-3: a clean G0439 needs (a) an earlier clean G0438 for that member, or (b) the member is over 65 (66 or
    more) on the date of the member's earliest wellness visit. The scenario row for G0439 has min_age 66.

    Today member ZZM000000009 has a G0439 on 000108 (2026-07-24) at age 65 with no earlier G0438, and the
    yearly-visit scenario row starts at 65.
    """
    assert SCENARIOS.exists(), f"{SCENARIOS.relative_to(ROOT)} does not exist"
    rows = [r for r in _csv(SCENARIOS) if r["procedure_code"] == WELLNESS_YEARLY]
    assert rows, "scenarios.csv has no G0439 rows to check"
    problems = [
        f"scenario {r['scenario_id']} min_age {r['min_age']}"
        for r in rows
        if int(r["min_age"]) < YEARLY_MIN_AGE
    ]
    members = _members()
    occurrences = _clean_occurrences(frozenset({WELLNESS_FIRST, WELLNESS_YEARLY}))
    for mid, by_proc in sorted(occurrences.items()):
        firsts = [d for d, _cid in by_proc.get(WELLNESS_FIRST, [])]
        yearly = by_proc.get(WELLNESS_YEARLY, [])
        if not yearly:
            continue
        earliest = min([d for d, _cid in yearly] + firsts)
        age = _age_on(str(members[mid]["dob"]), earliest)
        for d, cid in yearly:
            has_earlier_first = any(f < d for f in firsts)
            if not has_earlier_first and age <= 65:
                problems.append(f"{mid} G0439 on {cid} ({d}) with no earlier G0438 and age {age} at the first wellness visit")
    assert not problems, f"R3-3: yearly wellness without a first visit or age over 65 ({len(problems)}):\n" + "\n".join(problems)


# ---------------------------------------------------------------- R3-4 frames once per year


def test_r3_4_frames_are_bought_at_most_once_per_member_per_365_days() -> None:
    """R3-4: on clean claims, a member has at most one V2020 (frames) in any 365 days.

    Today member ZZM000000030 has frames on 000036 (2025-12-24) and 000234 (2026-11-20), with two different
    eye diagnoses (H5203 farsighted, H5213 nearsighted).
    """
    occurrences = _clean_occurrences(frozenset({FRAMES}))
    problems = [
        pair
        for mid in sorted(occurrences)
        for pair in _too_close(occurrences[mid][FRAMES], f"{mid} V2020")
    ]
    assert not problems, f"R3-4: frames repeated inside 365 days ({len(problems)}):\n" + "\n".join(problems)


# ---------------------------------------------------------------- R3-5 one unit for office visits and screenings


def test_r3_5_office_visit_and_screening_lines_bill_one_unit() -> None:
    """R3-5: on clean claims, every line whose procedure is an office procedure or screening service (by its
    description in procedures_fictional.csv) has units equal to 1.

    Today ten clean lines bill two or three units, for example 000020 (ZZ200 and ZZ211 at 2), 000070 (ZZ221 at 3)
    and 000193 (ZZ310 at 4).
    """
    assert PLAN.joinpath("procedures_fictional.csv").exists(), "data/plan/procedures_fictional.csv does not exist"
    visit_codes = {
        r["code"]
        for r in _csv(PLAN / "procedures_fictional.csv")
        if any(word in r["description"] for word in OFFICE_OR_SCREENING_WORDS)
    }
    assert visit_codes, "no office or screening codes found in procedures_fictional.csv"
    claims = _claims()
    problems: list[str] = []
    for cid in _clean_ids():
        for proc, dos, _pos, units in _lines_of(claims[cid]):
            if proc in visit_codes and units != 1:
                problems.append(f"{cid} {proc} on {dos} bills {units} units")
    assert not problems, f"R3-5: {len(problems)} office or screening lines bill more than one unit:\n" + "\n".join(problems)


# ---------------------------------------------------------------- R3-6 catheter tray for retention, not cystitis


def test_r3_6_catheter_tray_is_for_retention_not_cystitis_alone() -> None:
    """R3-6: every A4310 (catheter insertion tray) scenario row lists R339 (retention of urine) and no N30 (cystitis);
    every clean A4310 claim has R339 among its diagnoses.

    Today the urinary-tray row lists N390|N3000, and 000088, 000106 and 000141 carry N3000 without R339.
    """
    assert SCENARIOS.exists(), f"{SCENARIOS.relative_to(ROOT)} does not exist"
    problems: list[str] = []
    for r in _csv(SCENARIOS):
        if r["procedure_code"] != CATHETER_TRAY:
            continue
        dx = r["dx_codes"].split("|")
        if RETENTION not in dx:
            problems.append(f"scenario {r['scenario_id']} lacks {RETENTION}")
        cystitis = [d for d in dx if d.startswith(CYSTITIS_PREFIX)]
        if cystitis:
            problems.append(f"scenario {r['scenario_id']} lists cystitis {cystitis}")
    claims = _claims()
    for cid in _clean_ids():
        claim = claims[cid]
        if CATHETER_TRAY in {proc for proc, _d, _pos, _u in _lines_of(claim)} and RETENTION not in _dx_of(claim):
            problems.append(f"{cid} bills {CATHETER_TRAY} with {_dx_of(claim)}")
    assert not problems, f"R3-6: catheter tray without retention ({len(problems)}):\n" + "\n".join(problems)


# ---------------------------------------------------------------- R3-7 B12 injection needs a B12 diagnosis


def test_r3_7_b12_injection_needs_a_b12_diagnosis() -> None:
    """R3-7: every J3420 (B12 injection) scenario row and every clean J3420 claim has E538 or D519, never D649 alone.

    Today the b12-shot row lists E538|D649, and 000195 and 000201 carry D649 without a B12 code.
    """
    assert SCENARIOS.exists(), f"{SCENARIOS.relative_to(ROOT)} does not exist"
    problems: list[str] = []
    for r in _csv(SCENARIOS):
        if r["procedure_code"] != B12_SHOT:
            continue
        dx = set(r["dx_codes"].split("|"))
        if UNSPECIFIED_ANEMIA in dx:
            problems.append(f"scenario {r['scenario_id']} lists {UNSPECIFIED_ANEMIA}")
        if not dx & B12_DX:
            problems.append(f"scenario {r['scenario_id']} has no B12 diagnosis")
    claims = _claims()
    for cid in _clean_ids():
        claim = claims[cid]
        if B12_SHOT in {proc for proc, _d, _pos, _u in _lines_of(claim)} and not set(_dx_of(claim)) & B12_DX:
            problems.append(f"{cid} bills {B12_SHOT} with {_dx_of(claim)}")
    assert not problems, f"R3-7: B12 injection without a B12 diagnosis ({len(problems)}):\n" + "\n".join(problems)


# ---------------------------------------------------------------- R3-12 deductible met never above the plan deductible


def test_r3_12_deductible_met_never_exceeds_the_plan_deductible() -> None:
    """R3-12: for every member, deductible_met_cents is at most the plan's deductible in benefits.csv. The plan's
    deductible is the largest deductible_cents among its network rows (the stricter in-network row would be 25000).

    Today six QF-PLUS members (members.jsonl lines 6, 12, 18, 24, 30, 36) show 100000 met against 50000.
    """
    benefits = _csv(PLAN / "benefits.csv")
    ceiling: dict[str, int] = defaultdict(int)
    for row in benefits:
        ceiling[row["plan_id"]] = max(ceiling[row["plan_id"]], int(row["deductible_cents"]))
    problems = [
        f"{mid} on {rec['plan_id']}: {rec['deductible_met_cents']} met, plan deductible {ceiling[str(rec['plan_id'])]}"
        for mid, rec in sorted(_members().items())
        if int(rec["deductible_met_cents"]) > ceiling.get(str(rec["plan_id"]), -1)
    ]
    assert not problems, f"R3-12: deductible met above the plan deductible ({len(problems)}):\n" + "\n".join(problems)


# ---------------------------------------------------------------- R3-14 licences name the plan and fixture data


def test_r3_14_licences_name_data_plan_and_data_fixtures() -> None:
    """R3-14: data/LICENSES.md names data/plan/ and data/fixtures/ (DATA.md §6 item 5: the invented tables).

    Today the file names only the CMS-derived directories icd10cm, hcpcs, mce and pos.
    """
    assert LICENSES.exists(), f"{LICENSES.relative_to(ROOT)} does not exist"
    text = LICENSES.read_text(encoding="utf-8")
    missing = [name for name in ("data/plan", "data/fixtures") if name not in text]
    assert not missing, f"R3-14: data/LICENSES.md does not name {missing}"
