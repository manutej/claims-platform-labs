# Adversarial data review, wave 3, round 2: re-run of sections 1, 2 and 4

Date: 2026-12-09. Revision: `4df3652` (branch `claude/determined-newton-3ewk3f`). The reviewer built none of this data and
did not write the fix. Nothing was edited or committed except this file. `spec/MUTATIONS.md` was not opened or searched.

Scope: sections 1, 2 and 4 of `spec/DATA-REVIEW-W3.md`, re-run against the current data after commits `ee427f5` and
`4df3652`, plus a check of each fix W3-F-1 to W3-F-9. `spec/DATA-FIX-W3.md` was read as a list of claims to test, not as
evidence. W3-F-10 to W3-F-21 were out of the fix's scope and are only listed where they still bear on a score.

Method: `./lab run pipeline`, `bun tools/gen-expected.ts --check`, `bun tools/gen-plan.ts --check`,
`bun tools/gen-fixtures.ts --check`, `./lab test`, `bun test` in `tools/`; then scratch Python scripts (not committed) that
read only `data/plan`, `data/fixtures`, `data/expected`, `contracts/examples` and `out/`: an independent re-adjudication of
every payable line, a per-member deductible replay, an independent count of findings, a string comparison of every claim
across fixture, goldens and examples, a scenario match of every line, and an identifier scan.

**Verdict: SHIP.** No must-fix is open. Every axis scores 4 or more. Seven should-fix items are listed; S-1 and S-2
should be closed before the next regeneration.

## 1. Scores

| Axis | Score | Why |
|---|---:|---|
| Fictional | 5 | 14 ten-digit values, none passes the real NPI check digit; 40 member IDs, all `ZZM` plus nine digits; no name, address, email, SSN-shaped or MBI-shaped value in fixtures, goldens or examples |
| Realistic | 4 | plan pays 79.8 percent of allowed, nobody pays a deductible twice, one charge per provider and code; what is left is small (N-1, N-2, S-3) |
| Consistent | 4 | fixtures, goldens and all 16 examples agree to the character and `counts.json` now agrees with AUD-2; `ONTOLOGY.md` examples still cite wrong claims (S-4) and one new story line contradicts its own claim (S-3) |
| Explained counts | 4 | every number in `DATA.md` §10.1 and `DATA-FIX-W3.md` §5 reproduces; one sentence in `DATA.md:483` is wrong (S-5) |
| Teachable | 4 | the deductible, COD-1 and the first appeal now show what their laws say; W3-F-10, F-11 and F-12 are untouched and still read badly (S-6) |

## 2. Section 1 re-run: what passed

| Check | Result |
|---|---|
| Goldens reproduce | `out/coded.jsonl` and `out/adjudicated.jsonl` equal the goldens byte for byte; `audited` plus `rejects`, sorted as text, equals `pipeline.jsonl`; all three generator `--check` runs pass; `./lab test` exits 0 (106 passed, Maven green, 37 passed acceptance, xlang 16 of 16); `bun test` 86 pass |
| Arithmetic | independent re-adjudication: 0 mismatches on 277 payable lines of 295; every line balances (billed = paid + adjustments); totals equal `control-totals.json` for the plan and for all 40 members |
| **ADJ-3 replay per member (W3-F-1)** | **no member's summed `MEMB-201` exceeds the deductible left on the row that applies.** Only four members have anything left on a row they use, and they hold five claims: `ZZM000000009` (QF-PLUS, 25000 met) one out-of-network claim 092, takes 25000 of 25000; `ZZM000000014` (0 met) claims 090 and 219, take 2129 + 11500 = 13629 of 50000; `ZZM000000023` (40000 met) claim 032, 10000 of 10000; `ZZM000000027` (QF-PLUS, 15000 met) claim 174, 10000 of 10000. The 23 `QF-STANDARD` members at 50000 have 50000 left out of network and have no out-of-network claim (133 in, 0 out), which `DATA.md:306` already rules. Replayed on seeds 3 and 7 as well: none over |
| **AUD-2 count (W3-F-2)** | 2 distinct findings, 9 placements, 9 claims with a finding, at most one finding per claim. `counts.json` `audit` is `{claims_with_findings 9, findings 2, in 215, out 215}`: both match. `units-ceiling` evidence 150, 204, 210; `bypass-saturation` evidence 022, 050, 059, 180, 188, 211; all nine from provider `1900000028`; each finding sits on exactly its evidence |
| Other counts | 236 in; intake rejects 9 (INT-1 3, INT-2 2, INT-3 4); coding rejects 12 (COD-2 3, COD-3 4, COD-4 2, COD-5 3); 215 audited; edit-denied lines 13 on 10 claims; adjudication-denied lines 18. All equal `counts.json` |
| Labels | all 21 rejects carry their label's law; every edge claim that reaches adjudication is denied for its label's law and no other; no clean claim has a denial |
| Codes | 297 diagnoses on accepted claims, all billable in the release for the date; `release_id` right on all 215; every procedure is in the HCPCS table or the fictional table |
| Canonical form | `coded.jsonl`, `adjudicated.jsonl` and `pipeline.jsonl` are canonical JSON; the first two are in input order |
| Once-per-member rules | wellness, vaccines and screenings: no member repeats one in a year |
| Half-cent lines | six one-line claims at 3500 bps (012, 082, 104, 172, 205, 214) and two at 1000 bps (007, 125) |

## 3. Section 2 re-run: the batch in numbers

215 audited claims, 295 lines. Billed 35,944.46; allowed 24,161.45; plan paid 19,269.19 (53.6 percent of billed, 79.8
percent of allowed). Member share 4,892.26: deductible 586.29, coinsurance 4,305.97. Plan write-off 11,783.01: above fee
schedule 3,732.51, denials 8,050.50 (of which `PLAN-112` 6,689.76). Denied lines 18 of 295 (EDT-3 8, EDT-1 3, EDT-2 2,
ADJ-1 2, ADJ-4 2, ADJ-2 1), all on edge claims. Network: 190 claims in, 25 out. 11 of 215 claims pay nothing: 9 denied
edge claims and the two claims of `ZZM000000014`, which sit wholly inside the deductible. 1 of 40 members with claims
receives no plan payment. 67 of 293 priced lines are billed under the fee. The 21 rejects billed 2,426.86.

Every figure in `DATA-FIX-W3.md` §5 and `DATA.md` §10.1 reproduces.

## 4. Section 4 re-run: scenario stories against the output

293 of 295 lines match a scenario row on procedure, first diagnosis, age, sex and place of service. All 271 lines on clean
claims match. The two that do not are edge claims built not to: claim 018 (`ZZ111` at POS `98`, the ADJ-2 case) and
claim 109 (`ZZ900`, which has a story and no table row).

| Scenario | Round 1 disagreement | Now |
|---|---|---|
| `zz-screening` | seven colon checks by video; 046 at age 32; 046 and 141 for hypertension | closed: no `Z1211` line at POS `02` or `10`; table split into `Z0000` at `11\|10\|02\|19` and `Z1211` at `11\|19` |
| `zz-diagnostic`, `zz-therapy`, `zz-minor` | edge claims for hypertension or under the age row | closed: every edge claim without a diagnosis fault matches a row (001, 003, 044, 072, 073, 085, 102, 108, 145, 150, 204, 210, 216) |
| `ZZ900` | no scenario and no story | story added, and the story is wrong for the one claim that uses it (S-3) |
| vaccines, wellness | all at one place | closed: flu 11, 12, 19 two each; wellness 02, 11, 12; pelvic, pap, prostate, PSA split between 11 and 19 |

R3-8 and R3-10 (story wording, low) were not re-checked.

## 5. Each should-fix from round 1

| ID | Verdict | Evidence |
|---|---|---|
| W3-F-3 | fixed | 30 accepted claims write a non-canonical `raw` (19 dotted and lower, 14 lower, 9 dotted, counted per diagnosis); COD-1 reproduces every `code`; every dot is after the third character; all 16 examples and the two files in `acceptance/fixtures/contract/` equal the pipeline's record byte for byte |
| W3-F-4 | fixed | `APL-2027-0001` on claim 145: DOS 2025-10-20, proof of receipt 2026-10-15, corrected line allowed 7800, paid 7020; `appeal-decision.01.json` `net_cents` 7020 |
| W3-F-5 | fixed | `APL-2027-0011` `units_correction` 2 on a line of 4; 2 + 4 + 4 = 10 against 6, still denied; filed on day 181 |
| W3-F-6 | fixed | claim 150: 8 units become 6, billed 154160 becomes 115620 (19270 a unit), allowed 111600; claim 210 line 1: 77080 becomes 38540 |
| W3-F-7 | fixed | see section 4 |
| W3-F-8 | fixed, one new wrinkle | see section 4 and S-3 |
| W3-F-9 | fixed | 269 (billing NPI, code, rate class) keys; one key has two unit charges, and it is the INT-3 reject 075 with its fixed bad amount. Billed over fee: median 1.13, range 0.78 to 1.40; the seven lines under 0.90 are three half-cent claims with set amounts and four lines dated after the 2026-07-01 fee rise |

**`QF-PLUS` members met at 50000, not 25000 (the fix's stated deviation): right.** ADJ-3 gives a member one met amount
and compares it with whichever row applies. 18 claims put a `QF-PLUS` member out of network, where the deductible is
50000. At 25000 each of those claims would take another 25000, which is W3-F-1 again. The cost is that 50000 is above
the plan's in-network deductible of 25000, which a reader may find odd (N-1).

## 6. Findings

### Must-fix

None.

### Should-fix

**S-1 The contract examples have no generator and no test that ties their later sections to the pipeline.**
Where: `contracts/examples/*` (16), `acceptance/fixtures/contract/*` (2); `DATA-FIX-W3.md` §6 item 1.
Today they are right: each was compared with the pipeline's own record and is byte-equal. The risk is the next
regeneration. Any generator change renumbers claims. `test_data_review_r1.py` then goes red on the claim sections, and
someone rebuilds 18 files by hand or with a script nobody can read. What no test checks at all: the `coding`, `edits`,
`adjudication` and `audit` sections of the ten later-stage examples, the two appeal examples against `appeals.jsonl`, and
the two appeal decisions (`net_cents` 7020, `dismissed`). Those can drift with every test green.
Fix: commit `tools/gen-examples.ts` with a `--check` mode beside the other three generators, and add one test: every
chain example is a line of `out/` or `data/expected/` for its stage, each appeal example is a line of `appeals.jsonl`,
and `appeal-decision.01` `net_cents` equals the `readjudicated.jsonl` line's paid amount.

**S-2 `gen-expected.ts` leaves `out/plan-APL-2027-0002/`** (W3-F-21, still true). A full copy of `data/plan` with one
member's coverage changed sits in `out/`. Not shipped, but a learner who lists `out/` after the appeals lab finds a
second plan. Fix: delete it at the end of the tool run.

**S-3 The new `zz-retired` story contradicts the claim that uses it.**
Where: `data/plan/scenario_stories.csv` (last row), `data/plan/procedures_fictional.csv` (`ZZ900`, terminated
2026-09-30), `data/expected/adjudicated.jsonl` claim `CLM-2026-000109` (DOS 2026-08-08).
The story says the plan retired the service on 2026-09-30, "so every unit billed is over it". The claim is dated 53 days
before that date and is denied by a limit of zero. A learner reads a service refused as retired while it was still
active. (It has to be dated before the termination date, or INT-3 would reject it first.)
Fix: drop the date from the story: "A fictional service the plan is withdrawing: its unit limit is already zero, so
every unit billed is over it."

**S-4 `ONTOLOGY.md` examples still name claims and values the data does not have** (W3-F-13, untouched, now slightly
worse). `:400` gives `units-ceiling` evidence 188, 190, 197; the real evidence is 150, 204, 210, and claim 188 now
carries the other finding, `bypass-saturation`. `:88` logs claim 131 as an INT-1 reject; the INT-1 rejects are 106, 107
and 118. `:164` uses `3900000016` and `190000001`; the fixtures carry `3900000024` and `190000002`. `docs/laws/` will be
generated from this file. Fix: use the real IDs, or mark the examples as invented and use IDs above 000236.

**S-5 One wrong sentence in `DATA.md` §10.3.** `spec/DATA.md:483` says "36 of 40 members have `deductible_met_cents`
50000". 34 have 50000, two have 100000, four have less. `DATA.md:106` words it correctly. Fix: "34 of 40".

**S-6 W3-F-10, F-11, F-12 are still open** (out of the fix's scope). A finding with law `EDT-2` on six claims where
EDT-2 decided nothing; rejects that do not name the duplicate or the diagnosis; `readjudicated.jsonl` records that do
not say which appeal they answer, one of them (claim 108) with input sections identical to the original and a different
result, and one (claim 210) for an appeal that is dismissed. `DATA.md` §10.1 explains the last two. Fix as round 1 said;
at the least, carry those explanations into `docs/laws/audit.md` and `docs/appeals/APPEALS-SPEC.md` when they are written.

**S-7 After `APL-2027-0003` the `units-ceiling` finding rests on two claims** (W3-F-18, still true for claim 150).
Fix: one sentence in the appeals spec, or move the appeal to another EDT-3 claim.

### Nice

- **N-1** 36 of 40 members have met the deductible on every date from 2025-10-01 to 2026-12-04, across a plan-year
  change, and `QF-PLUS` members show 50000 met against an in-network deductible of 25000. Both follow from ADJ-3's
  no-carry rule and are the right trade. One sentence in `docs/laws/adjudication.md` would stop the question.
- **N-2** Claim 018 (ADJ-2) bills `ZZ111` at 147.00; the same provider bills it at 86.19 on claims 114, 145 and 236.
  After `pos_correction` the readjudicated line is the same provider, code and rate class at a second price. Use the
  provider's own charge on the edge claim.
- **N-3** `MEMB-201` appears on five claims of 215 (2.4 percent of allowed). Enough to teach ADJ-3: two claims wholly
  inside it, three with deductible, coinsurance and a payment. Do not let a later change remove them.
- **N-4** All nine claims with a finding, and 65 percent of denied money (5,202.90 of 8,050.50), come from provider `1900000028` (W3-F-17).

## 7. Spot-check list

All 215 accepted claims were compared as strings: the claim built from the fixture equals the golden with the later
sections removed, in `coded.jsonl`, `adjudicated.jsonl` and `pipeline.jsonl`; 0 differences. Twelve drawn at random
(seed 20261209), plus the example claims and rejects, read line by line:

| Claim | Label | What was read | Result |
|---|---|---|---|
| 071 | clean | raw `s6000xa`, `w010xxa` to `S6000XA`, `W010XXA`; `ZZ112` billed 16236, allowed 12000, paid 9600 | equal |
| 074 | clean | `G0008`, billed 2084 under the fee, paid 1667 | equal |
| 096 | clean | three lines at POS 12, paid 7200, 2701, 14400 | equal |
| 108 | ADJ-4 | `ZZ200`, DOS after coverage end, denied `PLAN-131` | equal |
| 139 | clean | `J2270` 2 units and `A4550` at POS 22 | equal |
| 158 | clean | raw `h52.4` to `H524`; `V2020` paid 4720 | equal |
| 163 | clean | `L1830` for `M2550`, paid 5520 | equal |
| 164 | clean | `G0438` with `ZZ100` at POS 12 | equal |
| 181 | clean | `ZZ211` and `ZZ100`, member born 2026-03-10 | equal |
| 190 | clean | `QF-PLUS` in network, 1000 bps, paid 18720 | equal |
| 197 | clean | three lines, two diagnoses | equal |
| 198 | clean | `QF-PLUS` out of network, 3000 bps, paid 910 and 349 | equal |
| 169 | clean | examples `.01` at all five stages; raw `s72.001a`; 18500, 3700, 14800 | byte-equal to the pipeline record at each stage |
| 204 | EDT-3 | examples `.02` at all five stages; raw `i48.91`; 4 + 3 units denied; finding evidence 150, 204, 210 | byte-equal at each stage |
| 106, 114 | INT-1, COD-3 | `reject.01`, `reject.02` | byte-equal to the reject lines |
| 145, 210 | ADJ-1, EDT-3 | `appeal.01`, `appeal.02` against `appeals.jsonl`; decisions against `readjudicated.jsonl` and APL-1 | equal; net 7020; day 181 |

## 8. Summary

| ID | Severity | Where | Fix |
|---|---|---|---|
| S-1 | should-fix | `contracts/examples/*`, `acceptance/fixtures/contract/*` | commit `tools/gen-examples.ts` with `--check`; one test tying examples to the pipeline |
| S-2 | should-fix | `tools/gen-expected.ts`; `out/plan-APL-2027-0002/` | delete the plan copy after the run |
| S-3 | should-fix | `scenario_stories.csv` `zz-retired`; claim 109 | drop the date from the story |
| S-4 | should-fix | `ONTOLOGY.md:88, 164, 400` | real IDs, or IDs outside the batch |
| S-5 | should-fix | `DATA.md:483` | "34 of 40" |
| S-6 | should-fix | W3-F-10, F-11, F-12 | as round 1; explanations into the generated docs |
| S-7 | should-fix | claim 150, `APL-2027-0003` | one sentence, or move the appeal |
| N-1 to N-4 | nice | section 6 | none required |
