# Adversarial data review, round 1 (Wave 1 cell 1.5)

Reviewer built none of this data. Scope: DATA.md §6 items 1, 4, 5, 6 of this round, plus §7 and §8; attacked `data/plan/*`,
`data/fixtures/*`, `contracts/examples/*`, `acceptance/fixtures/*`, `spec/*`. Nothing edited. `spec/MUTATIONS.md` not read.
Method: ad hoc scripts (scratch, not committed) that join claims to members, providers, fee schedule, ICD tables, HCPCS table
and labels. Line numbers in `claims.jsonl` and `labels.jsonl` equal the claim number (`CLM-2026-000143` is line 143).
No web search was available; name-collision confidences are pattern reasoning only.

## What passed (so it is not re-checked)

- Members: all 236 claims name a member in `members.jsonl`; embedded DOB equals the member DOB on every claim.
- Providers: every billing and care-team NPI is in `providers.jsonl`, except the three intended INT-1 cases (lines 20, 38, 65).
  All 12 shipped NPIs pass the fictional check and fail the real one. A scan of every tracked file found no other real-valid
  10-digit value under `data/`, `contracts/`, `tools/`, `tests/`, `acceptance/` (hits only in `spec/`, see F-11).
- Diagnoses: every clean-claim diagnosis is billable in the FY table for its date of service (0 failures in 200).
- Procedures: every clean-claim code is in the HCPCS table or `procedures_fictional.csv`; every one has a fee for its place of
  service rate class on its date; billed amount is within 60 to 140 percent of fee times units on all 200 (0 outliers).
- Coverage: no clean claim is outside coverage, before birth, or after death. The only out-of-coverage claims are the two
  ADJ-4 edge cases (lines 72, 113). No claim has two dates of service.
- Age edits: the only claims that violate an age list are the three COD-5 cases (106, 108, 187), as labelled.
- Counts: 200 clean / 36 edge; 9 intake + 12 coding rejects; 215 reach edits; 11 distinct appeal IDs plus one byte repeat. All match §4.
- Labels, 15 sampled against ONTOLOGY (lines 4, 20, 40, 48, 72, 92, 106, 108, 116, 131, 139, 150, 171, 195, 224): all follow
  from the claim data and the law. Duplicate pairs 94/95 and 186/189 match cleanly. Claim 4 is the XU-on-day-one case and is correct.
- Licensing counts: 0 numeric (CPT-shaped) codes in claims, fee, PTP, unit-limit, procedure files (`"code":"[0-9]{5}"` and
  `^[0-9]{5},`: 0 hits); 0 numeric rows in the HCPCS table; 0 X12 segment strings (`ISA*`, `CLM*`, `SV1*`, `NM1*`, `CAS*`, `CLP*`,
  `HL*`) in shipped files; 0 NCCI/MUE/CARC/RARC rows. The only "NCCI"/"MUE"/"CPT" text in `data/` is the disclaimer line and
  `LICENSES.md` exclusions. Contact-detail scan (email, phone, SSN shape, URL) of plan, fixtures, contracts: 0 hits except the
  `$schema` URL.

## Findings

### MUST-FIX

**F-1 Examples contradict the fixtures they cite** (`contracts/examples/*`, `acceptance/fixtures/contract/*`).
Evidence: member `ZZM000000042` has DOB `2007-12-20` in `members.jsonl:39` but `1961-03-04` in 14 example files
(`claim.01.json`, `claim.02.json`, `coded-*`, `edited-*`, `adjudicated-*`, `audited-*`, and the two acceptance fixtures). Claim IDs
are reused with different content: `CLM-2026-000131` is a COD-3 edge case (M7221, ZZ202, 2026-09-30) in `claims.jsonl:131` but the
examples show `s72.001a`, ZZ120, 2026-10-14; `CLM-2026-000188` is a clean claim with A4550/ZZ150/Q0092 but the examples show
ZZ120+ZZ121 with E11.65; `000207` and `000211` are clean in `labels.jsonl` but `reject.01/02.json` reject them; `000189` is an
INT-2 duplicate in the fixtures but is cited as the audit evidence partner of 188. `appeal.01.json` and `appeal-decision.01.json`
cite `CLM-2026-000245`, which does not exist (file ends at 236). Learners will look these up.
Fix: either use IDs above 236 clearly marked as example-only (for example `CLM-EX-0001`) with a member that is in neither table, or
rebuild each example from a real fixture line (same member DOB, NPIs, lines, label). Add a test that resolves every ID, member and
DOB in the examples against the fixtures.

**F-2 Prostate and cervical/breast screening on one claim** (`claims.jsonl:143`, `:177`).
Evidence: 143 has Q0091 (pap smear) with Z124 (cervical screening) and G0102 (prostate DRE) with Z125 (prostate screening); 177 has
G0101 (pelvic/breast exam) and Z1231 (screening mammogram) with G0102 and G0103 (PSA). One member cannot receive both sets; any
coder rejects this on sight. The absence of a sex field does not make it plausible.
Fix: split the sets by member (Z124/Z1231/Q0091/G0101 on one half of members, Z125/G0102/G0103 on the other) and never mix on a
claim. Add the rule to the §4 realism row and a test.

**F-3 Impossible age and diagnosis** (`claims.jsonl:3`, `:233`).
Evidence: line 3, member `ZZM000000002`, age 0 (DOB 2025-04-20, DOS 2025-10-02): E119 type 2 diabetes. Line 233, age 0:
J449 COPD, G8929 chronic pain, M2550. Line 141, age 12: T360X1A with D649 and a morphine injection at home (POS 12).
Fix: for members under 12 draw diagnoses only from a pediatric-safe subset (R-codes, J069, J029, H6690, B349, S-injury codes,
Z23); exclude E11x, J449, I10, I4891, G8929, F329 for them. DATA.md §7.7 only constrains Z0000; add an age floor per diagnosis.

**F-4 Systematic dx/procedure mismatches: the claims are random draws, not clinical stories.**
Counts (clean claims) and lines:
- Poisoning dx (T391X1A, T360X1A) or head injury (S060X0A, S0990XA) paired with cane, crutches, knee immobilizer, surgical tray,
  morphine or portable x-ray setup: 11 claims (lines 8, 66, 97, 101, 107, 123, 141, 172, 186, 204, 222). Crutches or a knee brace
  for a penicillin poisoning or a concussion is absurd.
- V2020 (vision frames) on 8 claims, every one with urinary or respiratory dx and none with an eye dx (lines 10, 32, 39, 90, 105,
  111, 126, 232).
- J3420 (B12 injection) or J1100 (dexamethasone) with N390 or L03115 as the only plausible link: lines 13, 17, 60, 83, 147, 216.
Fix: replace the free draw with a per-procedure dx pool (A4253, A4206, J1815 diabetes; V2020 eye codes if the Level II set lacks
eye ICD codes, drop V2020 or add H52 family; injuries pair with fracture or sprain supplies only; Z23 for vaccine admin).
Declare the pool as a table in `tools/fixtures-gen/dx.ts` so a test can assert it.

### SHOULD-FIX

**F-5 Place of service against service** (16 lines). G0008 or G0009 (vaccine administration) at POS 10 or 02 (telehealth): lines 30, 43,
57, 130, 211, 214, 235. G0121 (colon screening), G0102 (DRE), G0103 and Q0091 (pap collection) at POS 02: lines 42, 47, 143, 165, 177.
V2020 (frames purchase) at POS 21, 22, 23 (inpatient, ED, outpatient hospital): lines 39, 105, 111, 126. Also 19 claims put DME
(E0100, E0105, E0114, L1830) at POS 21 to 23. The ADJ-2 laws need lines at POS 10, 02, 22, but only for pricing, so give those POS
values to codes where they are plausible (E/M-like ZZ codes, G0438 which is telehealth-eligible) and keep injectables, vaccines,
screenings and DME in 11, 12, 19, 21 for hospital-administered injectables only. §4 realism row should cover POS, not only dx.

**F-6 Fee table looks like a modulo cycle, not a schedule** (`fee_schedule.csv`). The same ten values repeat across unrelated codes:
2500 for G0008, A4310 and V2020; 10400 for G0009 and E0100; 18300 for G0438 and G0102; 7200 for G0439 and G0103; 19900 for J1100 and
Q0092; 16700 for A4253 and E0105; 12000 for J0696 and L1830. So pneumococcal administration (G0009) costs four times the flu
administration (G0008), glucose strips cost more than ceftriaxone, and a DRE costs the same as an annual wellness visit. Not wrong
for the laws, but a coder will notice. Fix: hand-set 25 fees to rough proportion and keep ZZ cycling.

**F-7 Appeals decided before the claim existed** (`appeals.jsonl` lines 9, 10, 11). All 11 appeals carry `decision_date` 2026-11-10.
Claim 196 was created 2026-11-19, claim 224 on 2026-12-08, claim 199 on 2026-11-21: the appeal decision precedes the claim's
receipt. Lines 10 and 11 also file in May 2027 (future, by design for the APL-1 day-180 boundary). Fix: for these three appeals pick
claims created before 2026-11-10 (the ADJ-1 edge claim 150 or a clean claim), or move the decision date per appeal and keep one
pair on 2026-11-10 for the APL-1 boundary. Appeal line 4 files 2026-12-10, one day after the stated as-of date; harmless, note it.

**F-8 Age-edge variety is thin on young members.** Member 1 (6 months at the one use) is used only in claim 139, a COD-3 case with
M722 (plantar fibromatosis in an infant). Edge cases need not be clinical, but 139 is also the only COD-3 `M722` row; use an adult.

**F-9 `G0438` appears from age 45** (for example line 6; Medicare annual wellness visit). Plan is fictional, so legal, but the
CMS definition targets Medicare beneficiaries. Either note it in `LICENSES.md` realism notes or restrict G0438 and G0439 to age 65
and over (the members list has 65 and 90).

### NOTE

**F-10 Plan and name collision (reasoned, not searched).** Names in shipped data and confidence of no collision:
Quillfeather Health Plan 85 percent (invented compound, no known US plan; trademark or search check still owed by a human, DATA.md
§3 requires one); `QF-STANDARD`, `QF-PLUS` 90 percent (internal IDs); `ZZM#########` 99 percent (not an SSN or MBI shape);
`CLM-`, `APL-` IDs 99 percent. There are no provider names, clinic names, member names, addresses, phone numbers or emails
anywhere in the data. Real surname plus full DOB plus ZIP is not present: DOB appears only beside `ZZM` IDs with no name or
geography. One residual: member 10 is age 90 (DOB 1936-01-15), and ages over 89 plus a full date are the HIPAA safe-harbor class;
fictional, so fine, but flag it if a lab is ever used with real-looking names.

**F-11 Real-valid NPI strings in `spec/`** (`spec/ONTOLOGY.md:76, 155` and `spec/DATA.md:166` carry `1234567893`, the CMS example;
`spec/ONTOLOGY.md:156` carries `1900000013`, which passes the real check). `spec/` does not ship and §8.4 already says so. Replace
`1900000013` before wave 6 copies it.

**F-12 Reason-code text resembles CARC phrasing** (`reason_codes.csv`): "Duplicate of an earlier claim" (CARC 18 is "Exact duplicate
claim/service"), "Filed after the timely filing limit" (CARC 29), "Billed above the fee schedule" (CARC 45). These are short
common phrases, not copied lists and use our own numbering, so risk is low; no change required, but do not add more rows by
reading from a CARC list.

**F-13 Procedures without fees.** Ten ZZ codes in `procedures_fictional.csv` have no fee row (ZZ152, ZZ302, ZZ303, ZZ311, ZZ312,
ZZ320, ZZ321, ZZ330, ZZ390, ZZ900). None is on a clean claim; ZZ900 is on edge claim 116 which is denied before pricing. Correct,
but a lab that prices one will hit PLAN-130. Document it in `data/plan/` README or a comment line.

**F-14 Item 6 (fetcher byte-for-byte reproduction) not run.** The fetcher needs three CMS downloads and the sandbox cache holds
only pinned files; the network path is blocked here. Treat DATA.md §6.6 as open, not passed.

## Summary

| ID | Severity | Where | Issue |
|---|---|---|---|
| F-1 | must-fix | contracts/examples/*, acceptance/fixtures/contract/* | DOB, claim content, and one claim ID disagree with fixtures |
| F-2 | must-fix | claims.jsonl:143, 177 | prostate and cervical/breast services on one member |
| F-3 | must-fix | claims.jsonl:3, 233, 141 | infant with diabetes, COPD, chronic pain |
| F-4 | must-fix | claims.jsonl (about 30 lines) | random dx/procedure pairing: poisoning with crutches, vision frames with UTI |
| F-5 | should-fix | claims.jsonl (16 + 19 lines) | vaccines and screenings by telehealth, DME and frames in hospital POS |
| F-6 | should-fix | fee_schedule.csv | ten fee values cycled across unrelated codes |
| F-7 | should-fix | appeals.jsonl:9-11 | decision predates claim creation |
| F-8 | should-fix | claims.jsonl:139 | plantar fibromatosis in an infant |
| F-9 | should-fix | claims.jsonl (G0438 at 45) | Medicare-only wellness code at age 45 |
| F-10 | note | plan names | Quillfeather 85 percent clear; human search owed |
| F-11 | note | spec/ONTOLOGY.md:156 | real-valid NPI in a non-shipped file |
| F-12 | note | reason_codes.csv | CARC-like phrasing, low risk |
| F-13 | note | procedures_fictional.csv | 10 codes without fee |
| F-14 | note | fetcher | §6.6 not run |

Licensing: clean (item 2, 0 hits). Identity and PHI shape: clean. Consistency of claims, members, providers, dates, fees: clean.
Clinical realism: fails.

**Verdict: HOLD.** Fix F-1 to F-4, re-run the same joins and the 10-claim realism sample, then SHIP-DATA. F-5 to F-9 should land in the same pass because they share the generator change (diagnosis and POS pools).
