# Adversarial data review, wave 3 (cell 3.8): the real outputs

Date: 2026-12-09. Revision: `564f11d`. The reviewer built none of this data. Nothing was edited or committed except this
file. `spec/MUTATIONS.md` was not opened or searched. Scope: `DATA.md` §6 items 2 and 3 on `data/expected/*` and on `out/`
after `./lab run pipeline`. Read first: `CLAUDE.md`, `LAB-DOCTRINE.md`, `DATA.md`, `ONTOLOGY.md`, reviews R1 to R3 (their
closed findings are not repeated).

Method: scratch Python scripts (not committed) that join `out/audited.jsonl` and `out/rejects.jsonl` to labels, members,
providers, benefits, the fee schedule, the scenario table, both ICD-10-CM tables and the HCPCS table; an independent
re-adjudication of every payable line; an independent identifier scan. In `data/expected/adjudicated.jsonl` the line number
is the position among the 215 audited claims, not the claim number; both are given where it matters.

**Verdict: HOLD.** Two must-fix findings (W3-F-1, W3-F-2). Three axes score 3.

## 1. What passed (so it is not re-checked)

| Check | Result |
|---|---|
| Goldens reproduce | `out/coded.jsonl` and `out/adjudicated.jsonl` equal the goldens byte for byte; `audited` plus `rejects`, sorted as text, equals `pipeline.jsonl`; `bun tools/gen-expected.ts --check` passes; `acceptance/test_pipeline.py` 5 passed |
| G-3 | the repo's test passes (3 passed with its two planted-value self-tests). Independent scan of `data/expected/*` and `out/*`: 12 ten-digit values, all in `providers.jsonl`, 0 pass the real check digit, 12 pass the fictional one; 40 member IDs, all `ZZM` plus nine digits; no name, address, phone, email, SSN-shaped or MBI-shaped value; no name-like key among the 54 key paths; every five-digit number is a cent amount, none sits in a code field. The three INT-1 values never reach an output (a reject carries the claim ID only) |
| §6 item 2 | all 318 diagnoses on the 215 accepted claims are billable in the release for the date; `coding.release_id` is right on all 215; every procedure is in the HCPCS table or the fictional table. All 36 edge cases are refused for their label's law and no other; no clean claim has a denial; the 21 rejects match their labels |
| Arithmetic | independent re-adjudication (fee by rate class and date, `min(billed, fee * units)`, deductible in line order, coinsurance half up): 0 mismatches on 279 payable lines; every line balances; the totals equal `control-totals.json` |
| Built-in positives seen in output | six half-cent lines at 3500 bps (claims 016, 027, 079, 172, 189, 218) and one more at 1000 bps (223); claim 191 passes with `ZZ310` 2 + 4 units, exactly at the limit |
| Canonical form | `coded.jsonl` and `adjudicated.jsonl` are canonical JSON in input order |
| Once-per-member rules | wellness, vaccines and screenings: no member repeats one in the output |

## 2. The batch in numbers

215 audited claims, 297 lines. Billed 29,225.03; allowed 20,252.23; plan paid 7,475.07 (25.6 percent of billed, 36.9 percent
of allowed). Member share 12,777.16: deductible 11,326.93, coinsurance 1,450.23. Plan write-off 8,972.80: above fee schedule
1,884.21, denials 7,088.59 (of which `PLAN-112` 5,703.08). Denied lines 18 of 297 (EDT-3 8, EDT-1 3, EDT-2 2, ADJ-1 2,
ADJ-4 2, ADJ-2 1), all on edge claims. Network: 197 claims in, 18 out. **125 of 215 claims pay nothing; 110 of those have
no denial.** 15 of the 38 members with claims receive no plan payment at all.

## 3. Findings

### Must-fix

**W3-F-1 The deductible is charged again on every claim, so members pay several times their deductible.**
Evidence: `data/expected/control-totals.json:177-182` (member `ZZM000000032`: `MEMB_cents` 168371, `paid_cents` 0) against
`data/plan/members.jsonl:32` (`QF-STANDARD`, `deductible_met_cents` 10000) and `data/plan/benefits.csv:3` (deductible
50000). That member has 16 claims, all paid 0, and 1,458.14 of `MEMB-201` in calendar 2026 alone against 400.00 left to meet.
The same holds for 13 members; five pay more than even their out-of-network deductible would leave them (members 008, 019, 026,
032, 033; `control-totals.json:45, 111, 147, 177, 183`). Cause: ADJ-3 starts every claim from `deductible_met_cents`
(`ONTOLOGY.md:346-348`, "never carries from one claim to another"), and 18 of 40 members start below their in-network deductible.
The rule is a fair simplification; the data makes it produce an impossible result. It is also the reason for the numbers
in section 2, and in a course about finding defects a learner will take it for a planted bug.
Fix (data only, no law changes): in `tools/gen-plan.ts` set `deductible_met_cents` to the full in-network deductible for
every member except three or four, give those few at most one or two claims in `tools/fixtures-gen`, and add a generator
check that no member's summed `MEMB-201` exceeds the deductible left. Keep the two `QF-STANDARD` members at 100000 for the
half-cent lines. Regenerate fixtures and goldens. Target after the fix: plan pays more than half of allowed.

**W3-F-2 `counts.json` counts 9 findings; AUD-2 says a count of findings counts distinct findings (2).**
Evidence: `data/expected/counts.json:8` (`"findings": 9`) against `spec/ONTOLOGY.md:398` ("A count of findings counts
distinct findings"). `DATA.md` §10.2 item 2 rules that both numbers stand, but it left the law's sentence and the golden's
key name in contradiction, and `docs/laws/audit.md` will be generated from that sentence. Copilot asked "how many findings
did audit write" answers 2 from the law and 9 from the golden P-1 points at.
Fix: write both in the golden, `"audit": {"claims_with_findings": 9, "findings": 2, "in": 215, "out": 215}`, and have P-1
check both (one test edit). If the owner keeps 9 alone, rename the key to `finding_placements` and amend AUD-2's sentence.
This is the pick that `GREEN-RUN-W3.md` ASK 2 left to this review: count distinct, and keep the placements beside it.

### Should-fix

**W3-F-3 The contract examples do not show what the pipeline writes for the claims they name.**
`contracts/examples/claim.01.json:1` has `"raw":"s72.001a"` for `CLM-2026-000171`; `data/expected/adjudicated.jsonl:153`
has `"raw":"S72001A"`. The same for `claim.02.json:1` (`"i10"`) and `adjudicated.jsonl:174` (`CLM-2026-000193`, `"I10"`),
and for the eight later-stage examples of both claims. `tests/data/test_data_review_r1.py:218` normalises `raw` before it
compares, so no test sees it. The larger loss: all 333 diagnoses in `out/claim.jsonl` are already canonical, so COD-1 and
S-1 change nothing anywhere in the batch and a learner cannot see either law act.
Fix: in the generator write `raw` dotted or lower-case on about 30 clean claims, 171 and 193 among them
(`s72.001a`, `i10`); regenerate; drop the normalisation at `test_data_review_r1.py:218`.

**W3-F-4 The first appeal is overturned and pays nothing.** `data/expected/readjudicated.jsonl:1` (`CLM-2026-000141`):
corrected line allowed 11400, `MEMB-201` 11400, paid 0. `contracts/examples/appeal-decision.01.json:1` is therefore
`"outcome":"overturned","net_cents":0`, the opposite of APL-3's own example (net +14800). Fix: put `APL-2027-0001` on a
late claim of a member who has met the deductible (W3-F-1's fix may do it); the zero case can stay on a later appeal.

**W3-F-5 A units correction that raises the units.** `data/fixtures/appeals.jsonl:11` (`APL-2027-0011`, `units_correction`
6, line 1) against `data/expected/adjudicated.jsonl:215` (`CLM-2026-000236`, line 1 has 4 units). The "correction" takes
the claim from 12 units to 14 against a limit of 6 (`readjudicated.jsonl:6`). `spec/DATA.md:438` says it "fixes line 1";
line 1 was never over. Fix: `units_correction` 2 (2 + 4 + 4 = 10, still denied, and the sentence becomes true), and reword
`DATA.md:438`.

**W3-F-6 A corrected claim keeps the charge for the units it gave up.** `readjudicated.jsonl:3` (`CLM-2026-000186`): units
8 become 6, billed stays 103714, allowed 103714, paid 93343. The provider is paid in full for 8 units after admitting 6.
`DATA.md:432` states the rule; the result is still not believable. Fix: scale `billed_cents` with the units in
`tools/gen-expected.ts` (integer: `billed * new_units / old_units`, floor), or add `billed_correction` to the evidence.

**W3-F-7 Colon checks by video.** `data/plan/scenarios.csv:37, 44, 51, 64, 71` allow `Z1211` at POS `02` and `10`; the
output has seven: `adjudicated.jsonl:19, 33, 77, 85, 162, 173, 175` (claims 021, 036, 083, 092, 181, 192, 194). The story
(`scenario_stories.csv:29`) says "a checkup or a colon check". Fix: split each row: `Z0000` at `11|10|02|19`, `Z1211` at
`11|19` only.

**W3-F-8 Edge claims that contradict the story of the code they carry** (R3-11, residue; these are the records learners
read most). Single-line cases that could match and do not: claim 141 (`adjudicated.jsonl:125`, `ZZ210` screening for
`I10`; it is also the first appeal) and claim 186 (`:167`, `ZZ310` for `I10` at age 33; the row starts at 50; it is in the
audit finding and the third appeal). Two-line cases, all with `I10`: 002 (`:2`, age 32), 025 (`:23`, six therapy units for
hypertension), 046 (`:42`, a screening at 32), 047, 098 (`:90`), 117. Claim 049 (`:45`) carries `ZZ900`, which has no
scenario, no story and no fee row. Fix: 141 on `ZZ200`; 186 on a member of 50 or over; for the two-line cases a first
diagnosis both codes' rows share where one exists (`M2550` covers minor, diagnostic from 50 and therapy); one story line for
`ZZ900` ("a retired fictional service the plan no longer pays").

**W3-F-9 Charges are random per line, not per provider.** Billed is below the fee on 148 of 295 priced lines, so
`PLAN-145` appears on only half; real charges sit above the schedule. One provider bills one code at up to 1.9 times its own
price: `1900000028`, `ZZ310`, 129.64 to 248.68 a unit, and the three lines of `adjudicated.jsonl:215` (claim 236: same
code, same day, 4 units each) are billed 589.25, 994.73 and 798.31. Fix in the generator: one charge per (provider, code,
rate class), drawn once at 90 to 140 percent of the fee, so about a fifth of lines stay under the fee for ADJ-2's `min`.

**W3-F-10 A finding with law `EDT-2` on six claims where EDT-2 did nothing.** `adjudicated.jsonl:15` (claim 017) and
claims 042, 045, 136, 142, 148 (017 is also `pipeline.jsonl:129`): every line has `edits.status` `pass`, no denial, and the audit
section says `"law":"EDT-2","rule":"bypass-saturation"`. From the law ID alone a learner looks for an EDT-2 decision and
finds none; the rule lives in AUD-1. Fix: in `docs/laws/audit.md` and the schema description of `findings[].law`, say it
is the law whose behaviour the rule profiles, not a decision on this claim; or add `"by":"AUD-1"` (a MINOR schema change).

**W3-F-11 Rejects do not say what was wrong.** `data/expected/pipeline.jsonl:219, 220` (claims 039 and 055, `INT-2`,
`INTK-002` "Duplicate of a claim with a lower ID"): the record does not name the claim it duplicates (037 and 051).
`:223, 224, 235` (claims 097, 101, 234): law `COD-2` with reason `CODE-010`, whose row in `reason_codes.csv:6` says law
`COD-3`; no diagnosis `seq`. Claims 006 and 128: `COD-4` with one reason for two different faults. Fix: an optional
`detail` object on the reject record (`duplicate_of`, `seq`), IDs and sequence numbers only so G-4 holds; give COD-2 its
own reason row, or put `COD-2|COD-3` in the `law` column.

**W3-F-12 `readjudicated.jsonl` records do not say which appeal they answer.** Six records for eleven appeals, matched
only by `claim_id`, with nothing that marks them as corrected. `readjudicated.jsonl:2` (claim 107) has the same input
sections as `adjudicated.jsonl:97` and a different result, because the correction is in a copy of `members.jsonl` that the
record cannot show; to a learner that reads as a G-5 failure. The appeals lab reads this file (W3-3 item 2). Fix: a
committed `data/expected/readjudicated-index.json` (`appeal_id`, `claim_id`, the field corrected, old and new value), or
those four facts in `docs/appeals/APPEALS-SPEC.md` as a generated table.

**W3-F-13 `ONTOLOGY.md` examples name claims and values the data does not have** (§6 item 3; `docs/laws/` is generated
from this file). `:88` logs `CLM-2026-000131` as an INT-1 reject; 131 is clean and paid, and the INT-1 rejects are 076, 084
and 125. `:400` gives units-ceiling evidence 188, 190, 197: three clean claims from three providers; the real evidence is
186, 193, 236. `:164` uses `3900000016` and `190000001`; the fixtures carry `3900000024` and `190000002`.
Fix: use the real IDs and values, and add them to the §6 item 3 token check.

**W3-F-14 `data/expected/` has no fictional marker and no licence line.** Every plan table starts with `# FICTIONAL`;
the six goldens hold dates of birth beside member IDs, real ICD-10-CM codes and real HCPCS codes with nothing that says so,
and `data/LICENSES.md:86-90` covers `data/plan/` and `data/fixtures/` only. Fix: add `data/expected/` to that section and a
three-line `data/expected/README.md` (fictional, generated, how to regenerate).

### Notes

- **W3-F-15** Place of service clumps by scenario because places are dealt least-used first: 16 of 16 pelvic, pap,
  prostate and PSA lines are at POS `19` and none in an office; 8 of 8 wellness visits are by video; 9 of 12 vaccine lines
  are at home and none in an office; POS `21` holds only fictional tests (22 lines). The flu story says "clinic" for POS
  `19`, which `data/pos/pos.tsv` names "Off Campus-Outpatient Hospital". Weight the draw per scenario if fixtures are regenerated.
- **W3-F-16** `counts.json`: `edits.denied_lines` 13 and `adjudication.denied_lines` 18 are cumulative, not additive;
  `control-totals.json` covers the 215 audited claims only (the 21 rejects billed 1,832.47, which is in no total).
  `DATA.md:425` should say both.
- **W3-F-17** `DATA.md:455` says "the twin providers stay clean"; the fixtures hold one twin (`1900000036`), the other
  lives in the acceptance test. §4 does not say that the three `ZZ310` claims come from the bypass provider, which
  therefore has 9 claims, not 6.
- **W3-F-18** Claim 186 is evidence for `units-ceiling` and is overturned by `APL-2027-0003`; after the appeal the finding
  rests on two claims, under its own threshold. Worth one sentence in the appeals spec, or move the appeal to claim 193.
- **W3-F-19** `CLM-2026-` prefixes claims with 2025 dates of service and `APL-2027-` prefixes appeals filed in 2026.
  `ZZ900` is described as "retired" (`procedures_fictional.csv:42`) while active on claim 049's date. `tables_version`
  `plan-2026.4` names no file. None blocks.
- **W3-F-20** The twin design gives one member the same service from two providers on one day, both paid (017 and 022;
  139 and 142). Known and needed by AUD-1; say so in `docs/laws/audit.md`.
- **W3-F-21** `out/plan-APL-2027-0002/` (a full copy of `data/plan`) is left in `out/` by `gen-expected.ts`. Not shipped;
  delete it at the end of the tool run.

## 4. Scenario stories against the output

All 273 lines on clean claims match a scenario row (procedure, first diagnosis, age, sex, place). Scenarios whose story
and output disagree:

| Scenario | Disagreement | Finding |
|---|---|---|
| `zz-screening` | seven colon checks by video; claim 046 at age 32 (story: 45 or older); claims 046 and 141 for hypertension | W3-F-7, W3-F-8 |
| `zz-diagnostic` | claims 002 (age 32) and 186 (age 33) for hypertension; the story puts heart problems from 50 | W3-F-8 |
| `zz-therapy` | claims 002, 025, 098: therapy for hypertension; the story is joint, back or foot pain | W3-F-8 |
| `zz-minor` | claims 047, 117: a minor procedure for hypertension | W3-F-8 |
| (none) `ZZ900` | claim 049 has no scenario and no story | W3-F-8 |
| `flu-shot`, `pneumonia-shot` | story "office, home or clinic": no office line; POS `19` is a hospital outpatient department | W3-F-15 |
| `wellness-first-visit`, `wellness-yearly-visit` | story "in person or by video": 8 of 8 by video | W3-F-15 |

The other 18 stories match what the pipeline shows. `colon-screening` matches, though both claims (597.85) go wholly to the
deductible (W3-F-1). `zz-office` claim 061 at POS `98` is the ADJ-2 case and is meant to disagree. R3-8 and R3-10 (low,
story wording for the knee brace, the steroid shot and `zz-diagnostic`) are still open and not repeated.

## 5. `DATA.md` §10 counts table, verified

| Row | Claimed | Verified |
|---|---|---|
| Claims in 236; intake rejects 9 (3, 2, 4); coding rejects 12 (3, 4, 2, 3); 215 reach audit | true | counted in `out/rejects.jsonl` by stage and law |
| Audit findings 2 against 9: 6 + 3 placements | true | one `bypass-saturation` (6 claims), one `units-ceiling` (3 claims), both provider `1900000028`; no other claim has a finding. The naming is W3-F-2 |
| Edit-denied lines 13: 10 claims, EDT-3 denies 8 lines on 5 claims | true | EDT-3 lines: 025 (1), 049 (1), 186 (1), 193 (2), 236 (3) |
| Adjudication-denied lines 18 = 13 + 2 + 1 + 2 | true | |
| Claim 141 corrected pays 0 with no denial | true | W3-F-4 |
| Claim 236 stays denied, 14 units against 6 | true; "fixes line 1" is not | W3-F-5 |
| `APL-2027-0011` is day 181 | true | 2026-12-09 to 2027-06-08 |
| Goldens add about 512 KB; `data/` is 13,644,115 bytes | true | 511,891 and 13,644,115 over tracked files |
| Golden shapes and "read by" | true | not stated: W3-F-16 |

Every explanation of a difference is true. One sentence is wrong (W3-F-5) and one is loose (W3-F-17).

## 6. Scores

| Axis | Score | Why |
|---|---:|---|
| Fictional | 5 | nothing real or real-valid in any output; W3-F-14 is a label, not a leak |
| Realistic | 3 | W3-F-1 alone makes the money implausible; W3-F-6, W3-F-7, W3-F-9 |
| Consistent | 3 | the arithmetic and the labels are exact, but a law contradicts a golden (W3-F-2), the examples differ from the output (W3-F-3) and the law examples cite wrong claims (W3-F-13) |
| Explained counts | 4 | every number checks; one wrong sentence |
| Teachable | 3 | a typical paid or denied line reads well from its law IDs; the records in W3-F-1, 4, 5, 10, 11, 12 do not |

**Ship gate (every axis 4 or more, no must-fix): not met.** W3-F-1 and W3-F-2 need a regeneration of fixtures and goldens;
W3-F-3 to W3-F-9 belong in the same pass. Then re-run sections 1, 2 and 4 of this review; no full new round is needed.

## 7. Summary

| ID | Severity | Where | Fix |
|---|---|---|---|
| W3-F-1 | **must-fix** | `control-totals.json:177`; `members.jsonl:32`; 13 members | most members start with the deductible met; generator check |
| W3-F-2 | **must-fix** | `counts.json:8`; `ONTOLOGY.md:398` | `findings` 2 and `claims_with_findings` 9 |
| W3-F-3 | should-fix | `contracts/examples/claim.01.json:1`, `claim.02.json:1` | non-canonical `raw` in the fixtures |
| W3-F-4 | should-fix | `readjudicated.jsonl:1`; `appeal-decision.01.json:1` | first appeal pays more than 0 |
| W3-F-5 | should-fix | `appeals.jsonl:11`; `DATA.md:438` | `units_correction` 2 |
| W3-F-6 | should-fix | `readjudicated.jsonl:3` | scale the charge with the units |
| W3-F-7 | should-fix | `scenarios.csv:37, 44, 51, 64, 71` | no `Z1211` by video |
| W3-F-8 | should-fix | claims 141, 186, 002, 025, 046, 047, 098, 117, 049 | edge claims on story-valid carriers |
| W3-F-9 | should-fix | `adjudicated.jsonl:215`; 148 lines | one charge per provider and code |
| W3-F-10 | should-fix | `adjudicated.jsonl:15` and five more | say what `findings[].law` means |
| W3-F-11 | should-fix | `pipeline.jsonl:219, 220, 223, 224, 235` | `detail` on rejects; COD-2 reason |
| W3-F-12 | should-fix | `readjudicated.jsonl:2` | index by appeal |
| W3-F-13 | should-fix | `ONTOLOGY.md:88, 164, 400` | real IDs |
| W3-F-14 | should-fix | `data/expected/`; `LICENSES.md:86` | marker and licence line |
| W3-F-15 to 21 | note | section 3 | none required |
