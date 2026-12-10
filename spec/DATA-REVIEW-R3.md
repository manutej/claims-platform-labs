# Adversarial data review, round 3

Date: 2026-12-09. The reviewer built none of this data and saw no earlier round before forming a view. Nothing was edited or
committed. `spec/MUTATIONS.md` was not read. Read first: `DATA.md` §3, §4, §9 and the data. `DATA-REVIEW-R1.md` and
`DATA-REVIEW-R2.md` were read last (section 6).
Method: scratch Python scripts (not committed) joining claims to members, providers, labels, the scenario table, the fee
schedule, both ICD-10-CM tables, the HCPCS table and the age lists. `tests/data` was run read-only: 69 passed.
In `claims.jsonl` and `labels.jsonl` the line number equals the claim number (`CLM-2026-000169` is line 169).

**Verdict: HOLD, narrowly.** One must-fix (R3-1), a one-line generator rule of the same class R2 already ruled must-fix.
Everything R1 and R2 called must-fix is closed. No licensing, identity or cross-file defect was found.
After R3-1 and a regeneration, re-run the frequency script and ship; no fourth round is needed.

## 1. Clinical sense of the scenario table and stories

Code existence, by script: all 25 Level II codes are in `data/hcpcs/hcpcs2027-jan.tsv` and active on every date used. All
56 ICD-10-CM codes in the table exist; 54 are billable in both releases, `M722` in FY2026 only and `M7221` in FY2027 only,
and the fixtures use each on the right side of 2026-10-01 (0 failures in 200 clean claims). All 30 `ZZ` codes are in
`procedures_fictional.csv`. The scenario codes equal the fee schedule's 55 codes. 27 scenario ids, 27 stories, same set.

Rows a certified coder would keep as they are: flu shot, pneumonia shot (age 50), first wellness visit, pap collection,
pelvic and breast exam, prostate exam, PSA, colon screening (45 to 85, outpatient), ceftriaxone, steroid shot, frames,
diabetes supplies, insulin, crutches, cane, surgical tray, morphine for fractures, portable x-ray at home, and all `zz-` rows.

Rows I would change:

| ID | Severity | Where | What a coder sees | Fix |
|---|---|---|---|---|
| R3-3 | should-fix | `scenarios.csv:6`; `claims.jsonl:108` | `G0439` is a *later* yearly visit, but the row starts at 65, the same age as the first visit. Member 009 turned 65 on 2026-05-02 and has the "later" visit on 2026-07-24 with no first visit | `min_age` 66 on the `G0439` row; story line 6 "66 or older" |
| R3-6 | should-fix | `scenarios.csv:14`; `scenario_stories.csv:13`; `claims.jsonl:88, 106, 141` | A catheter insertion tray is for a patient who cannot pass urine. A bladder infection alone does not support it, and three of the six claims give it to men of 18, 21 and 37 with acute cystitis | Diagnoses `R339` (retention of urine, billable in both releases) and `N390`; story "An adult who cannot pass urine gets a catheter insertion tray" |
| R3-7 | should-fix | `scenarios.csv:15`; `claims.jsonl:201, 216` | B12 shot for `D649` (anemia, unspecified) as the only reason. Payers want a B12 diagnosis | Replace `D649` with `D519` (vitamin B12 deficiency anemia, billable in both releases) |
| R3-8 | low | `scenarios.csv:27`; `scenario_stories.csv:21` | Knee brace for `M2550` (pain in an *unspecified* joint); the story says "ankle injury" but the row has no ankle code. Claims `:161` and `:184` are the RT/LT pair: both knees immobilised on one day for unspecified joint pain | `M25561` (pain in right knee) in place of `M2550`; drop "or ankle" from the story; put that RT/LT pair on a `ZZ` code |
| R3-9 | low | `scenarios.csv:13` | `J0120` injectable tetracycline is not in use (R2-7, accepted). Six claims carry it | Leave, or swap for `J0690` cefazolin (active in the table) |
| R3-10 | low | `scenario_stories.csv:15, 26, 27` | Story against row: "lung flare-up" is `J449` (COPD, not the flare-up code `J441`); `zz-minor` says "small injury" but lists a wrist fracture and a head injury; `zz-diagnostic` says "chest and heart problems from 50" but the row also has hip fracture, diabetes, joint pain, fatigue and hypertension, and abdominal pain and pneumonia at any age | Reword the three sentences to match the rows; no data change |

## 2. Walk of the claims

**Sample of 25** (`random.seed(20261209)`, `random.sample` over the clean claim ids in file order): 9, 47, 55, 60, 70, 73, 75,
79, 84, 88, 101, 117, 133, 137, 169, 188, 191, 194, 195, 210, 215, 218, 225, 232, 234. I then read all 200 clean claims.

- 19 of the 25 read as plain, believable stories (wrist fracture with morphine and a tray at 24; pap smear at 25; cane for
  knee arthritis at 62; first wellness visit at 71 by video; acetaminophen poisoning admitted at 41).
- Flagged in the sample: 169 and 218 (R3-1), 88 (R3-6), 234 (R3-4), 137 (R3-5), 194 (otitis media in a 1-year-old diagnosed
  by video, low).
- Age and sex, all 200: no adult diagnosis on a child, no sex conflict, no age-list violation (checked against
  `data/mce/age_edits.tsv`), no service before birth, outside coverage or after death, one date of service per claim,
  no claim received before its service. Clean claims span ages 1 to 90.

**Per-member frequency over the whole clean set.**

| Service | Result |
|---|---|
| Wellness `G0438`, `G0439` | at most one per member; no member has both. Residue: R3-3 |
| Prostate `G0102`, `G0103` | at most one per member |
| `G0121`, `G0101`, `Q0091`, `ZZ` screening | at most one per member |
| Flu shot `G0008` | 5 claims, 5 members. Low: `:96` is a flu shot on 2026-05-08, out of season |
| **Pneumonia shot `G0009`** | **member 010 (age 90) twice in five days: `:169` on 2026-11-03 and `:218` on 2026-11-08, two providers** |
| Frames `V2020` | member 030 twice in 11 months, R3-4 |

**R3-1 (must-fix): pneumococcal vaccine twice in five days.** `claims.jsonl:169` and `:218`. The vaccine is given once, or
as two different products at least eight weeks apart; a payer denies the second as a duplicate. Both claims are labelled
clean and paid. The R2 once-per-member rule (`tools/fixtures-gen/frequency.ts`, the `FIXED` map) covers wellness, prostate
and screening but not vaccines. Fix: add `G0009: "pneumonia"` and `G0008: "flu"` to `FIXED`, regenerate, add a test.
(The comment at the top of that file says the fixture period is shorter than 365 days; it is 431 days. "Once" is still right.)

**R3-2 (should-fix): two walking aids on one claim.** `:66`, `:177` and `:202` each bill a cane (`E0100`) and a quad cane
(`E0105`) on the same day for one arthritic joint; `:157` bills crutches and a cane for a bruised hip. A supplier is paid for
one. Fix in the generator: at most one of `E0100`, `E0105`, `E0114` per claim (same shape as `onceOk`'s per-claim check).

**R3-4 (should-fix): contradicting eye diagnosis.** Member 030 buys frames for `H5203` (farsighted, both eyes) at `:36` and for
`H5213` (nearsighted, both eyes) at `:234`. Fix: add `V2020` to the once-per-member map; that removes the conflict.

**R3-5 (should-fix): units and stacking on visits and screenings.** A visit or a screening happens once on a day, but 10 clean
lines bill 2 or 3 units of a `ZZ` office or screening code (`:20`, `:24`, `:59`, `:104`, `:135`, `:137`, `:167`, `:194`, `:200`)
and 10 claims carry two or three different office-visit codes (`:7`, `:20`, `:65`, `:122`, `:139`, `:153`, `:175`, `:194`,
`:211`, `:230`); `:153` is three office visits for a 1-year-old's sore throat, by video. Fix: 1 unit for `zz-office` and
`zz-screening` lines and at most one `zz-office` code per claim. This is also R2's load cut 5.

**Edge cases (all 36 members walked).** Every case needs an adult except `Z00129` at 18 (`:204`) and `Z3800` at 1 (`:114`), and
has one. `O0900` at 65 is a woman. Counts per law match §4. Each case fails for its stated law.

**R3-11 (should-fix): edge cases are outside the scenario table where the law does not need them to be.** A learner reads
edge cases more than clean claims. Seven use `ZZ210`, a *screening* (story: "45 or older: a checkup or a colon check"), as
the carrier for hypertension, a fracture, or a heart or foot diagnosis, four of them under 45 (`:8`, `:120`, `:125`, `:136`, `:192`, `:203`,
`:223`); `:131` is six units of therapy for hypertension at 18; `:205`, which is `contracts/examples/claim.02.json`, is a
diagnostic row that starts at 50 on a 24-year-old. Fix in the generator: carry single-line edge cases on `ZZ200` with `I10`
(a valid `zz-office` row), `M722`/`M7221` cases on a therapy code, and give the `ZZ310` cases a member of 50 or over.
The two-line EDT cases cannot match (pairs cross categories); leave them.

## 3. Realness, licensing, consistency, appeals, fees (re-run independently)

| Check | Result |
|---|---|
| NPIs | 13 distinct ten-digit values starting 1 or 2 across `data/plan`, `data/fixtures`, `contracts`, `acceptance`; 0 pass the real check digit. Off-table values are the three INT-1 cases only (`1900000020`, `3900000024`, `190000002`) |
| People | no name, address, phone, email, SSN-shaped or MBI-shaped value. Member ids `ZZM` plus 9 digits. Ids jump from 039 to 042 (harmless) |
| Plan name | web search, exact phrase "Quillfeather Health Plan" and "Quillfeather" with health terms: no organisation found (nearest: Quil Health, Quartz). No collision |
| CPT | 0 five-digit numeric procedure codes in plan, fixtures, examples or the HCPCS table (every HCPCS row is one letter plus four digits). Modifiers used: `RT`, `LT`, `XS`, `XU` only, all Level II |
| NCCI, MUE | pair and limit tables hold `ZZ` codes only; layouts borrowed, rows invented |
| CARC, RARC, X12 | no X12 segment, no `CO-`/`PR-` group code, no remark code. Note R3-13 |
| Members and DOB | all 236 claims name a member in `members.jsonl`; embedded DOB equals the member's on every claim |
| Fees | 55 codes, both classes; billed is 60 to 140 percent of fee times units on all 313 clean lines; facility below non-facility everywhere; 14 codes change on 2026-07-01; `ZZ120` 18500/11200 |
| Examples | 16 files in `contracts/examples`, 2 in `acceptance/fixtures/contract` (byte-identical to their examples). Claims 179, 205, 8, 125, 148, 152, appeal ids, DOBs, dates and amounts all equal the fixtures. `adjudicated-claim.01`: 20 percent of 18500 is 3700, paid 14800, right for `QF-STANDARD` in network with the deductible met |
| Appeals | 12 lines, 11 ids, line 12 repeats line 1. Every claim resolves. Every decision is on or after the claim's received date; every filing is on or after the decision. `APL-2027-0010` is filed on day 180 (2026-12-09 to 2027-06-07) and `-0011` on day 181 (2026-11-10 to 2027-05-10): both sides of the boundary. Evidence dates fit (`:148` proof 2026-10-15 is inside the year; `:223` proof 2026-11-03 is the anniversary) |
| Timely filing | `:132`, `:197`, `:198` received exactly on the anniversary; `:148` one day late; `:223` 400 days |
| Death, coverage | member 013 (died 2026-03-15) has no clean claim after it; `:86` and `:105` are the two ADJ-4 cases |

Findings from this section:

- **R3-12 (should-fix): `deductible_met_cents` above the plan's deductible.** `members.jsonl:6, 12, 18, 24, 30, 36` are `QF-PLUS`
  members with 100000 met; the largest `QF-PLUS` deductible in `benefits.csv` is 50000. A learner reads "met 1,000.00 of a
  250.00 deductible". Fix: cap `QF-PLUS` at 50000 (the half-cent cases need `QF-STANDARD` only), or state in §3 that the field
  is year-to-date spend, not the amount met.
- **R3-14 (should-fix): `data/LICENSES.md` says nothing about `data/plan/` or `data/fixtures/`.** DATA.md §6 item 5 requires it
  "extended to the fictional tables". Add five lines: invented by us, no third-party source, which layouts are borrowed.
- **R3-15 (should-fix, spec only): `spec/DATA.md:369` says 28 scenarios.** Both files hold 27.
- **R3-13 (note): four reason codes echo X12 CARC numbers.** `reason_codes.csv:17, 18, 12, 15`: `MEMB-201` deductible (CARC 1),
  `MEMB-202` coinsurance (CARC 2), `PLAN-129` timely filing (CARC 29), `PLAN-145` above fee schedule (CARC 45). The wording is
  ours and short. Low risk; renumber if the owner wants no visible link. This extends R1 F-12.
- **R3-16 (note): fee against label.** `procedures_fictional.csv:15` "diagnostic service level 1" (`ZZ131`) costs 192.00;
  `:25` "diagnostic service level 3" (`ZZ202`) costs 30.00. Levels follow the code number, fees do not. Drop "level N" from
  the descriptions or leave. Drug fees are high (`fee_schedule.csv:35` insulin 19.00 per 5 units; R2 noted it). Drugs and
  equipment have two rate classes, which real schedules do not; the labs need both, so leave.
- **R3-17 (note):** member 001 (age 0) is on no claim, though §3 lists age 0 as covered. Clean dates of service are spread
  evenly over the week (58 at weekends, screenings included). Pap collection and pelvic exam never share a visit, which is
  the once-per-member rule working against habit. Preventive services take a deductible, and Medicare `G` codes sit on a
  plan with children; both follow from the no-CPT rule. None needs a change.

## 4. Learner load

Question: can a developer with no clinical background follow a typical claim from its story in under a minute?

- **Typical claim (126 of 200 have one line; 131 have one diagnosis): yes.** `grep G0103 data/plan/scenarios.csv` gives
  `psa-blood-test`, and the story reads "A man from age 50 has a prostate blood test". Two greps, about 20 seconds.
- **Not yet for a newcomer who has not been told.** Nothing a learner reads points at the stories: `README.md` does not
  mention `scenarios.csv` or `scenario_stories.csv`, and a claim carries no scenario id. **R3-18 (should-fix):** one README
  line ("what is this claim? look its procedure code up in `data/plan/scenarios.csv`, then read the story"), and a generated
  `scenario` key on each clean row of `labels.jsonl`, which already exists for people and check tools.
- **Harder cases.** 36 clean claims mix two scenarios (wellness plus office visits, `:7`); 74 have two or three lines; 69 have
  two or three diagnoses, and the second ones (`G4733`, `F329`, `E538`) are in no story, so each costs a lookup in a 6 MB
  table. R3-5 removes much of this. R2's cut 6 (two diagnoses at most) still stands as advice.
- `scenarios.csv` is 71 rows, 43 of them `zz-`, longest line 101 characters. Readable now. The stories are good.
- A claim is one 690-character line of nested FHIR JSON. That is the product's input shape; `contracts/examples/claim.01.json`
  is the readable form and should be the first thing a lab shows.

## 5. Summary

| ID | Severity | Where | Fix |
|---|---|---|---|
| R3-1 | **must-fix** | `claims.jsonl:169, 218`; `tools/fixtures-gen/frequency.ts` | `G0009` and `G0008` once per member; regenerate; test |
| R3-2 | should-fix | `claims.jsonl:66, 157, 177, 202` | one walking aid per claim |
| R3-3 | should-fix | `scenarios.csv:6`; `claims.jsonl:108` | `G0439` from 66 |
| R3-4 | should-fix | `claims.jsonl:36, 234` | `V2020` once per member |
| R3-5 | should-fix | 10 lines, 10 claims (section 2) | 1 unit and one code per claim for visits and screenings |
| R3-6 | should-fix | `scenarios.csv:14`; `claims.jsonl:88, 106, 141` | catheter tray for `R339`, not cystitis |
| R3-7 | should-fix | `scenarios.csv:15` | `D519` for `D649` |
| R3-11 | should-fix | 9 edge claims; `contracts/examples/claim.02.json` | edge cases on scenario-valid carriers |
| R3-12 | should-fix | `members.jsonl:6, 12, 18, 24, 30, 36` | cap or redefine `deductible_met_cents` |
| R3-14 | should-fix | `data/LICENSES.md` | cover `data/plan` and `data/fixtures` |
| R3-15 | should-fix | `spec/DATA.md:369` | 27, not 28 |
| R3-18 | should-fix | `README.md`; `labels.jsonl` | point learners at the stories |
| R3-8, 9, 10 | low | section 1 | optional |
| R3-13, 16, 17 | note | section 3 | none required |

R3-1 to R3-7 and R3-11 share one regeneration. The examples are built from named claims, so re-run the R1 example test after it.

## 6. Earlier findings

| Finding | Status | Evidence |
|---|---|---|
| R1 F-1 examples contradict fixtures | closed | every id, DOB, date and amount in the 18 example files equals the fixtures |
| R1 F-2 prostate and cervical services together | closed | sex column and member sex; 0 conflicts |
| R1 F-3 impossible age and diagnosis | closed | 0 adult diagnoses under 18; 0 age-list violations on clean claims |
| R1 F-4 random pairing | closed | 0 of 313 clean lines lack a scenario row |
| R1 F-5 place of service | closed | vaccines, screenings, frames and equipment sit in plausible places |
| R1 F-6 fee cycle | closed | hand-set; no value on more than three codes |
| R1 F-7 appeal before claim | closed | section 3 |
| R1 F-8 infant with plantar fibromatosis | closed | `:136` is 18; but see R3-11 for its carrier code |
| R1 F-9 `G0438` at 45 | closed | 65 and over; residue R3-3 |
| R1 F-10 name collision | closed | searched twice (R2 and this round) |
| R1 F-11 real-valid NPI in `spec/` | **open** | `spec/ONTOLOGY.md:156` still carries `1900000013`; `spec/` does not ship |
| R1 F-12 CARC-like phrasing | open as a note | extended by R3-13 |
| R1 F-13 ten `ZZ` codes without a fee | open as a note | still undocumented in `data/plan/`; none is on a priced line |
| R1 F-14 fetcher reproduction from an empty cache | **open** | not run in any round (needs the network); DATA.md §6 item 6 is unproven |
| R2-1 crutches for arm injuries | closed | `scenarios.csv:22` is lower-limb only; all six crutch claims fit |
| R2-2 per-member frequency | closed for the listed codes | same class reappears on a code the rule left out: R3-1 |
| R2-3 `Z1231` on `G0101` | closed | row lists `Z124` only |
| R2-4 `Q0092` in hospitals, head injuries | closed | POS `12` only; fractures only |
| R2-5 pneumonia shot from 19 | closed | `min_age` 50 |
| R2-6 cane for vague pain at 18 | closed | arthritis rows from 50; residue R3-2 |
| R2-7 `J0120` | open, accepted | R3-9 |
| R2-8 drugs and supplies at POS `21` | closed | `21` is gone from those rows |
| R2-9 colonoscopy place and age | closed | `22\|19`, 45 to 85 |
| R2-10 `zz-minor` concussion, `zz-screening` diseases | closed | both rows cut |
| R2 load 1 collapse `zz-` rows | not done, ruled | 71 rows; readable |
| R2 load 2 story | closed | `scenario_stories.csv`, 27 sentences |
| R2 load 3 diagnosis cap | closed | at most 8 per row |
| R2 load 4 drop hard scenarios | not done | optional |
| R2 load 5 lines and units | **open** | 74 multi-line claims, units to 4; R3-5 |
| R2 load 6 two diagnoses | **open** | 23 claims have three |
| R2 low: hip example at POS `11` | open, low | `claim.01.json` still an office |
| R2 low: flu shots out of season | open, low | `:96` in May |
| R2 low: members 001 and 003 unused | half closed | 003 is used (`:96`); 001 is not |

Nothing regressed.
