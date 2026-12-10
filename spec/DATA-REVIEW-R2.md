# Adversarial data review, round 2

Date: 2026-12-09. The reviewer built none of this data. Nothing was edited or committed. `spec/MUTATIONS.md` was not read.
Read before forming a view: `DATA.md` §3, §4, §5, §9 and the data. `DATA-REVIEW-R1.md` was read last (section 5 below).
Method: scratch Python scripts (not committed) that join claims to members, providers, labels, the scenario table, the fee
schedule, both ICD-10-CM tables and the HCPCS table. The tests under `tests/` were not run or trusted.
In `claims.jsonl` and `labels.jsonl` the line number equals the claim number (`CLM-2026-000113` is line 113).

**Verdict: HOLD.** Two must-fix findings (R2-1, R2-2). Both are small: one table row and one generator rule.
Everything R1 called must-fix is closed.

## 1. Scenario table (`data/plan/scenarios.csv`, 96 rows, 27 scenario ids)

Code existence, checked by script:

- All 25 Level II procedure codes are in `data/hcpcs/hcpcs2027-jan.tsv`, none terminated. All 30 `ZZ` codes are in
  `procedures_fictional.csv`. The 55 codes equal the fee schedule's 55 codes exactly.
- All 53 ICD-10-CM codes in the table exist. 51 are billable in both FY2026 and FY2027. `M722` is billable in FY2026 only
  (a header in FY2027) and `M7221` exists in FY2027 only. Both sit in the same `zz-therapy` rows (lines 40 and the five
  like it); the table has no date column, so the generator picks by date. In the fixtures it picks correctly (0 failures).
- All place-of-service codes are in `data/pos/pos.tsv` and in `pos_rate_class.csv`.
- Sex is restricted on exactly four rows (`G0101`, `Q0091` to F; `G0102`, `G0103` to M). That is right.

Rows I would change:

| ID | Severity | Line | Row | Problem a coder sees | Fix |
|---|---|---|---|---|---|
| R2-1 | must-fix | 23 | `crutches,E0114` | Diagnosis list includes `S52501A` (wrist fracture), `S42001A` (clavicle fracture), `S62101A` (carpal fracture), `S6000XA` (finger contusion). Nobody gets underarm crutches for a finger bruise, and a broken wrist or clavicle cannot bear a crutch. 4 of the 5 crutch claims hit this: `claims.jsonl:29`, `:52`, `:113`, `:158` | Keep only lower-limb codes: `S82101A\|S8010XA\|S93401A\|S8990XA\|S9031XA\|S7001XA` |
| R2-3 | should-fix | 7 | `pelvic-breast-exam,G0101` | `Z1231` means "screening mammogram". `G0101` is a hands-on pelvic and breast exam, not a mammogram. `claims.jsonl:104` puts the mammogram code on a 27-year-old; also `:56` | Replace `Z1231` with `Z1239` (other breast screening; billable in both releases, verify in the tables) or leave `Z124` alone |
| R2-4 | should-fix | 30, 31 | `portable-xray,Q0092` | `Q0092` is the set-up fee for bringing x-ray equipment to a patient. Hospitals have their own, so POS `21` and `22` are wrong (4 of 5 claims: `:18`, `:64`, `:125`, `:135`). The fifth, `:115`, is an x-ray set-up for a concussion (`S060X0A`), which is not imaged by x-ray | POS `12` only; drop `S060X0A` and `S0990XA` |
| R2-5 | should-fix | 4 | `pneumonia-shot,G0009` | Minimum age 19. Routine pneumococcal vaccination of healthy adults starts at 50. `claims.jsonl:196` (age 23) and `:192` (age 43) | `min_age` 50 |
| R2-6 | should-fix | 24, 25 | `walking-cane` | Age 18 with `M2550` (joint pain) gives a 23-year-old two canes in seven weeks (`:79`, `:102`) | Split the row: `M2550\|M5450` from age 50; injury codes from 18 |
| R2-7 | low | 13 | `antibiotic-shot,J0120` | Injectable tetracycline is essentially unused today; five claims carry it for pneumonia or cellulitis (`:4`, `:32`, `:118`, `:150`, `:214`) | Acceptable for a fictional plan. If a code is ever swapped, swap this one |
| R2-8 | low | 12, 14, 28–31 | drug and supply codes at POS `21` | A professional claim does not bill `A4310`, `J0696`, `J2270` separately for an inpatient; the hospital does. 14 clean lines | Drop `21` from these rows, or accept and say so in §9 |
| R2-9 | low | 11 | `colon-screening,G0121` | POS `11` (office) is unusual for a colonoscopy and `max_age` 120 allows screening a 90-year-old. Fixtures happen to use POS `22` and ages 53–75 only | POS `22\|19`; `max_age` 85 |
| R2-10 | low | 35 and like, 41 and like | `zz-minor` with `S060X0A`; `zz-screening` with `I10\|E785\|E039\|F329\|E119` | A "minor procedure" for a concussion (`:46` bills 7 units of them) and a "screening" whose first diagnosis is an established disease | Drop `S060X0A` from `zz-minor`; give `zz-screening` only `Z0000` and `Z1211` |

Rows I checked and would keep: flu shot, both wellness visits (age 65+, telehealth allowed), pap collection, prostate exam,
PSA, urinary tray diagnoses, B12 (`E538` does include B12 deficiency), steroid shot, eyeglass frames (presbyopia from 40),
diabetes supplies, insulin, knee immobilizer, surgical tray, morphine for fractures, hip fracture from age 50.

## 2. Sample of 25 clean claims (seed 20261209, `random.sample` over clean claims sorted by id)

Claims: 85, 233, 235, 216, 115, 130, 171, 226, 82, 197, 196, 190, 101, 210, 8, 71, 57, 220, 66, 73, 46, 79, 54, 134, 193.

- 20 read as plain, believable stories (pap smear at 23; UTI with a urinary tray and ceftriaxone in the emergency room;
  screening colonoscopy at 75; tibia fracture with a knee immobilizer; PSA at 71).
- Flagged: 196 (R2-5), 79 (R2-6), 115 (R2-4), 46 (R2-10), 233 (R2-8). None is as bad as what R1 found.
- `XS` on single-line claims (171, 220, 193) looks odd alone, but all are from audit provider `1900000028`; intended (AUD-1).

The table constrains only one line against the first diagnosis. Two things it cannot see, checked across all 200:

**R2-2 (must-fix): the same member gets once-only or yearly services again and again.** Evidence:

- `G0438` is the *first* wellness visit, once in a lifetime. Member 008 has it twice in 4 days (`claims.jsonl:224`, `:225`).
  Member 033 has it twice (`:55`, `:127`) with two yearly visits 31 days apart in between (`:89`, `:105`): four wellness
  visits in six months. Member 018 has the yearly visit (`:78`) five months *before* the first visit (`:147`).
- Screening colonoscopy twice in nine months for member 032 (`:36`, `:184`); the benefit is once in ten years.
- Member 018: prostate exam and PSA on 2026-11-20 (`:200`), PSA again on 11-25 (`:235`), exam again on 11-27 (`:229`).
  Members 008 and 032 also repeat inside a year (`:75`/`:174`, `:70`/`:222`).

Fix: in `tools/fixtures-gen/`, a per-member rule: at most one of each of `G0438`, `G0439`, `G0121`, `G0101`, `Q0091`,
`G0102`, `G0103` per member in the fixture period, and never `G0439` before `G0438`. No table change is needed. Add a test.

Secondary diagnoses (all 200): no adult-only diagnosis on a child, no sex conflict. Atrial fibrillation only from 61, COPD
from 41. Fall codes (`W010XXA`) only behind injuries. Sound. Low: flu shots in July and August (`:96`, `:122`).

## 3. R1 checks, re-run independently

| Check | Result |
|---|---|
| Members | all 236 claims name a member in `members.jsonl`; DOB matches on all. Members 001 and 003 have no claim at all (low: ages 0 and 9 exist in the member table but never in a claim) |
| Providers | every NPI is in `providers.jsonl` except the three INT-1 cases. All 12 pass the fictional check digit (constant 27) and fail the real one (24). `1900000020` and `3900000024` are not real-valid either |
| Diagnoses | 0 of 200 clean claims carry a code that is not billable in the release for its date |
| Scenario rule | 0 of 313 clean lines lack a matching row (procedure, first diagnosis, age, sex, place of service) |
| Coverage, dates | no clean claim before birth, outside coverage, after death, or received before service; one date per claim |
| Fees | 55 codes, both rate classes; facility below non-facility on every row; `ZZ120` 18500/11200; 14 codes change on 2026-07-01; no fee value on more than 3 codes; billed is 60–140 percent of fee times units on all lines. Level II fees are in rough proportion (colonoscopy 385.00, first wellness visit 179.00, flu shot 23.00). Low: `J1815` 19.00 per 5 units of insulin and `A4206` 3.00 per syringe are about ten times too high |
| Ages | clean claims span ages 1 to 90. Under 18: 16 claims, all pediatric-plausible |
| Appeals | 12 lines, 11 ids, line 12 repeats line 1. Every claim id resolves; every decision date is on or after the claim's received date; every filed date is on or after the decision |
| Edge cases | 36, counts per law match §4. All use adults except the two that need an age (`Z00129` at 18, `Z3800` at 1) |
| Examples | every claim, member and appeal id in `contracts/examples/*` and `acceptance/fixtures/contract/*` resolves in the fixtures, with the same DOB and date of service |
| Licensing | 0 numeric (CPT-shaped) codes in plan, fixture or HCPCS files; HCPCS prefixes are letters only; no payer or person names; no contact details |
| Realness | web search for the exact phrase "Quillfeather Health Plan": no organisation of that name found (R1 had no search). Member id is 12 characters, not an SSN or MBI shape |

## 4. Learner load

Question: can a developer with no coding background get a typical claim's story from the scenario table in under a minute?

- For the 22 Level II scenarios: **yes, by the scenario id alone** (`flu-shot`, `crutches`, `eyeglass-frames`). The ids are the
  best thing in the file. The diagnosis column is unreadable without a lookup (`S82101A`).
- For the `zz-` rows: **no.** 67 of 96 rows are `zz-`, with up to 33 diagnosis codes on a line 259 characters wide, and they
  are the same 11 row bodies copied across 30 codes. A learner who opens the file sees a wall.

Cuts, in order of value:

1. Collapse the 67 `zz-` rows to 11 (one per category and age band). Put the category on `procedures_fictional.csv` as a
   column and let the table key on it. 96 rows become about 40.
2. Add a `story` column in plain words ("flu shot at the office, at home or a clinic; any age from 1"). Then the under-a-minute
   test passes without any code lookup.
3. Cap diagnosis lists at about 6 per row. 33 adds nothing a learner can see.
4. Drop the scenarios nobody can picture: `portable-xray`, `urinary-tray`, `surgical-tray`, and the syringe half of
   `diabetes-supplies`. This needs the "exactly 25 Level II codes" rule in §4 relaxed to about 21.
5. Clean claims: 96 have two or three lines, some with 7 units of a fictional "minor procedure" (`:46`, `:134`). One or two
   lines and one unit by default would lose nothing the laws need (keep the EDT-3 limit cases).
6. Two diagnoses at most on a clean claim unless a law needs more (28 claims have three).

The contract example (`contracts/examples/claim.01.json`, claim 181) is a 90-year-old hip fracture seen at an office (POS `11`).
It is the first claim a learner meets; POS `23` (emergency room) would tell the story better.

## 5. R1 findings

| R1 | Status | Evidence |
|---|---|---|
| F-1 examples contradict fixtures | closed | all ids, DOBs and dates in examples resolve (section 3) |
| F-2 prostate and cervical services on one claim | closed | sex column plus member sex; 0 violations in 200 |
| F-3 impossible age and diagnosis | closed | no adult diagnosis under 18, first or secondary |
| F-4 random diagnosis and procedure pairing | closed, one residue | pairing is table-driven; the crutches row is the same class of defect (R2-1) |
| F-5 place of service against service | closed, residue | vaccines, screenings and frames are fixed; `Q0092` and drug/supply codes in hospital POS remain (R2-4, R2-8) |
| F-6 fee table cycles | closed | hand-set, no value on more than 3 codes |
| F-7 appeal decided before the claim | closed | every decision is on or after receipt |
| F-8 plantar fibromatosis in an infant | closed | the `M722` COD-3 case is now age 18 (`:132`); member 001 is unused |
| F-9 `G0438` from age 45 | closed | rows 5 and 6 start at 65; all 10 wellness claims are 65+. Frequency is the new problem (R2-2) |

Not in F-1 to F-9 but still open from R1: F-11 (`spec/ONTOLOGY.md:156` carries `1900000013`, which passes the real NPI
check; `spec/` does not ship).

## Summary

| ID | Severity | Where | Fix |
|---|---|---|---|
| R2-1 | must-fix | `scenarios.csv:23`; `claims.jsonl:29, 52, 113, 158` | crutches: lower-limb diagnoses only |
| R2-2 | must-fix | `claims.jsonl:224/225, 55/127, 89/105, 78/147, 36/184, 200/235/229` | per-member frequency rule in the generator |
| R2-3 | should-fix | `scenarios.csv:7`; `claims.jsonl:56, 104` | `Z1231` off `G0101` |
| R2-4 | should-fix | `scenarios.csv:30–31` | `Q0092` at POS `12` only, no head-injury codes |
| R2-5 | should-fix | `scenarios.csv:4` | pneumococcal from age 50 |
| R2-6 | should-fix | `scenarios.csv:24–25` | cane for pain codes from age 50 |
| R2-7 to R2-10 | low | see section 1 | optional |
| Load | should-fix | `scenarios.csv:32–98` | collapse `zz-` rows; add a `story` column |

**Verdict: HOLD** until R2-1 and R2-2 are fixed and the fixtures are regenerated. R2-3 to R2-6 are one-cell table edits and
should ride the same regeneration. Then SHIP-DATA without another full round; a re-run of the frequency script is enough.
