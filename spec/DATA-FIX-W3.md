# Data fix W3: the answer to `DATA-REVIEW-W3.md`

Date: 2026-12-09. Base: `HEAD` (after `564f11d`; the review is `36b0256`). Cell: data. Nothing is committed.
`spec/MUTATIONS.md` was not opened or searched. No law changed (`ONTOLOGY.md` is untouched).

Scope: the two must-fix findings W3-F-1 and W3-F-2 and the should-fix findings W3-F-3 to W3-F-9, in one regeneration.
W3-F-10 to W3-F-21 are not touched (see section 6), except where a fix below settled one on the way.

## 1. Finding by finding

| ID | What was wrong | What changed | Where |
|---|---|---|---|
| **W3-F-1** | A member's `deductible_met_cents` was low and ADJ-3 starts each claim from it (R-22), so 14 members paid the deductible again on every claim (`ZZM000000032`: 16 claims, 168,371 of `MEMB-201`, 400.00 left). | 36 of 40 members start with the deductible met (50000). The two `QF-STANDARD` half-cent members keep 100000. Four members do not (`ZZM000000009` 25000, `ZZM000000014` 0, `ZZM000000023` 40000, `ZZM000000027` 15000) and have one or two claims each, built in network (the first, out of network) so that their summed `MEMB-201` stays under what is left: a member with 25000 or less left gets one claim that allows more than that (deductible, coinsurance and a plan payment on one claim); `ZZM000000014` (50000 left) gets two small ones. All other draws take only members who have met it. | `tools/gen-plan.ts` (`DEDUCTIBLE_NOT_MET`), `tools/fixtures-gen/{tables,ctx,deal,specials,selfcheck}.ts` |
| **W3-F-2** | `counts.json` had `findings` 9; AUD-2 says a count of findings counts distinct findings (2). | `audit` is `{in 215, out 215, findings 2, claims_with_findings 9}`. P-1 checks both (the golden is compared whole; a plant of 9 in `findings` and of 2 in `claims_with_findings` each turned P-1 red). AUD-2 is quoted beside the check. | `tools/gen-expected.ts`, `acceptance/test_pipeline.py` (`_observed_counts`) |
| **W3-F-3** | The examples had `raw` `s72.001a` and `i10`; the pipeline's records had `S72001A` and `I10`; all 333 raw diagnoses were already canonical, so COD-1 and S-1 acted on nothing. | 30 claims write their diagnoses dotted (21), in lower case (21) or both. The two claims the examples are built from are among them (`s72.001a`, `i48.91`). The audit twins stay canonical (they are the same claims twice). INT-2 duplicates copy the original's writing. The normalisation in `test_data_review_r1.py` is dropped: the example now equals the fixture's raw text. The shared test helpers `_dx_of` read the canonical code (COD-1) and a new `_raw_dx_of` reads the text. | `tools/fixtures-gen/{dx,model,build}.ts`, `tests/data/test_data_review_r1.py:218-225` |
| **W3-F-4** | The first appeal paid 0 once overturned (opposite of APL-3's example). | Every edge claim now takes a member who has met the deductible. APL-2027-0001 is on claim 145 (ADJ-1); corrected, it pays 7020 (`appeal-decision.01.json`: `overturned`, `net_cents` 7020). A test pins it. | `tools/fixtures-gen/ctx.ts` (`findMember`) |
| **W3-F-5** | `APL-2027-0011` raised line 1 from 4 units to 6; `DATA.md:438` said it "fixes line 1". | `units_correction` is 2 (2 + 4 + 4 = 10 against a limit of 6: still denied). `DATA.md` §10.1 rewritten. A test checks that every units correction lowers its line and that the day-181 one leaves the claim over its limit. | `tools/fixtures-gen/appeals.ts`, `spec/DATA.md` |
| **W3-F-6** | A corrected claim kept the charge for the units it gave up. | `readjudicated` input: `billed_cents = floor(billed * new_units / old_units)` (claim 150: 8 units become 6, billed 115,620 after the scaling; claim 210 line 1: 4 units become 2, billed 38,540). | `tools/gen-expected.ts` |
| **W3-F-7** | `Z1211` (colon check) was allowed at places of service 02 and 10 (video). | `zz-screening` is two rows per code: `Z0000` at `11\|10\|02\|19`, `Z1211` at `11\|19`. Story reworded. | `tools/scenarios.ts` |
| **W3-F-8** | Edge claims carried a diagnosis their codes do not go with (141, 186, 002, 025, 046, 047, 098, 117) and `ZZ900` had no story. | An edge claim without its own diagnosis fault takes a first diagnosis that the scenario table gives every priced code on it, for the member's age and sex, place 11 and the release for the date (`carrierDx`). The default edge line is `ZZ111` or `ZZ200` (office), not a screening or diagnostic code. Edge bundles, the `ZZ310` claims and the units-ceiling claim use members of 50 or over. `scenario_stories.csv` has `zz-retired` for `ZZ900`. A test checks every non-COD edge claim line against the table. | `tools/fixtures-gen/{edge-base,edge-plan,edge-intake}.ts`, `tools/scenarios.ts` |
| **W3-F-9** | Charges were random per line (one provider billed `ZZ310` at 129.64 to 248.68 a unit; half the lines under the fee). | One charge per (billing NPI, code, rate class), drawn once at 90 to 140 percent of the fee at the base date, used for every unit and claim. Audit twins share one charge (`twin\|code\|class`) so they stay alike; fixed amounts (INT-3, ADJ-2, `ZZ900`) are marked `keep`. 67 of 293 priced lines (22.9 percent) are billed under the fee, so ADJ-2's `min` shows. A generator self-check and a test enforce one amount per key. | `tools/fixtures-gen/{ctx,model,specials,edge-base,selfcheck}.ts` |

Also done, because it was in the same draw (review W3-F-15, a note): the place of service is now the one the procedure has used least
(`q:` counter), not the one used least overall, so `zz-office`, wellness, vaccine and screening claims no longer sit at one place. The two vaccine
stories said "clinic" for place 19 (off-campus outpatient hospital); they now say "hospital outpatient clinic".

## 2. New and changed tests

| Test | File | Seen red first? |
|---|---|---|
| no member's summed `MEMB-201` exceeds the deductible they have left (replay of ADJ-3 over clean and `EDT-*` claims) | `tools/gen-fixtures.test.ts` ("the deductible is paid once") | **Yes, on the unfixed generator and plan: 14 members over** (for example `ZZM000000032`: 16 claims take 168,371 of 40,000 left; `ZZM000000019`: 10 claims, 158,283 of 50,000; `ZZM000000008`: 148,373 of 40,000). The companion test (3 or 4 unmet members, one or two claims each) was red too (25 unmet) |
| 36 of 40 members have met every deductible row they can use; none above the plan's highest | `tools/gen-plan.test.ts` | written with the fix |
| a colon check is never by video (table) | `tools/gen-plan.test.ts` | written with the fix |
| F-3, F-4, F-5, F-7, F-8, F-9 checks on the generated claims | `tools/gen-fixtures.test.ts` ("data review W3") | written with the fix |
| P-1 checks `findings` and `claims_with_findings` | `acceptance/test_pipeline.py` | planted `findings` 9, then planted `claims_with_findings` 2: red each time; restored |

The generator also fails loudly (`selfcheck.ts`) if a member who has not met the deductible has other than one or two claims, or if a provider charges
two amounts for one code and rate class. Seeds 0 to 12 and 42 all generate.

## 3. Changed expected values

"Cause" names the generator change. Everything under 3.1 is a test or a test helper; 3.2 is the committed data the tests read.

### 3.1 Tests and helpers

| file:line | Old | New | Cause |
|---|---|---|---|
| `acceptance/test_pipeline.py:420-429` (`_observed_counts`, audit) | `"findings": sum(len(findings))` (9) | `"findings"`: distinct findings (2) and `"claims_with_findings"`: claims carrying one (9), with the AUD-2 quotation | W3-F-2 (the golden now has both) |
| `acceptance/test_coding.py:386` (comment), `:394` (assert) | `"CLM-2026-000171"` | `good["claim_id"]` (the example's own ID; today `CLM-2026-000169`) | the claim the examples are built from moved from 171 to 169 (any generator change renumbers claims; the literal is no longer repeated) |
| `tests/data/test_data_review_r1.py:123-132` (`_dx_of`, new `_raw_dx_of`) | the text as the file holds it | the canonical code (trim, upper-case, remove one dot); `_raw_dx_of` returns the text | W3-F-3: 30 claims now write their diagnoses non-canonically; without this the prefix and equality checks of R1 (F-3, F-4, F-8, F-9 tests) read lower-case text and could pass on nothing |
| `tests/data/test_data_review_r1.py:223-225` | `ex_dx = [raw.replace(".", "").upper() ...]` compared with `_dx_of` | `ex_dx = [raw ...]` compared with `_raw_dx_of` | W3-F-3 (the normalisation is dropped, as the review asked) |
| `tests/data/test_data_review_r2.py:109-118`, `tests/data/test_data_review_r3.py:102-111` (`_dx_of`) | the text as the file holds it | canonical code, plus `_raw_dx_of` | W3-F-3, as above (R3-6 and R3-7 failed on `r07.1`-style text before the helper change) |
| `tools/gen-fixtures.test.ts:110-113` (`dxCodes`) | the text as the file holds it | `canonicalDx(rawDx(c))` | W3-F-3 (the billable, distinct-code, and edge-case tests judge the code, not the writing) |

### 3.2 Committed data the tests read (all regenerated, none edited by hand)

| file | Old | New | Cause |
|---|---|---|---|
| `data/expected/counts.json:3-8` (`audit`) | `{findings 9, in 215, out 215}` | `{claims_with_findings 9, findings 2, in 215, out 215}` | W3-F-2 |
| `data/expected/counts.json` (every other key) | claims in 236; intake 236, 227, 9; coding 227, 215, 12; edits 215, 215, 13; adjudication 215, 215, 18 | unchanged | the 36 edge cases are the same; no generator change touches a count |
| `data/expected/control-totals.json` `plan` | billed 2,922,503; paid 747,507; PLAN 897,280; MEMB 1,277,716 | billed 3,594,446; paid 1,926,919; PLAN 1,178,301; MEMB 489,226 | W3-F-1 (deductible met), W3-F-9 (charges), all draws; 38 members with claims became 40 |
| `data/expected/{coded,adjudicated,pipeline}.jsonl` | 215, 215 and 236 lines | the same line counts, every claim different | every change above (fixtures draw from one seeded stream) |
| `data/expected/readjudicated.jsonl` | 6 records; claim 141 paid 0; claim 186 billed 103,714 for 6 units (units raised) | 6 records; claim 145 pays 7,020; claim 150 billed 115,620 for 6 units; claim 210 line 1 billed 38,540 for 2 units | W3-F-4, W3-F-5, W3-F-6 |
| `data/fixtures/claims.jsonl`, `labels.jsonl` | 236 claims; 200 clean and 36 edge (13 laws) | 236 claims; 200 clean and 36 edge, same 13 laws and counts per law | all |
| `data/fixtures/appeals.jsonl` | 12 lines; `APL-2027-0011` `units_correction` 6; claims 141 (APL-0001), 236 (APL-0011) | 12 lines; `units_correction` 2; claims 145 and 210 | W3-F-5; renumbering |
| `data/plan/members.jsonl` | `deductible_met_cents` 0, 10000, 25000, 50000, 100000 by index | 50000 for 34 members, 100000 for two, four as in §1 | W3-F-1 |
| `data/plan/scenarios.csv`, `scenario_stories.csv` | 72 rows; screening rows `Z0000\|Z1211` at `11\|10\|02\|19`; 27 stories | 73 rows (screening split in two); 28 stories (`zz-retired`); flu and pneumonia stories reworded; screening story reworded | W3-F-7, W3-F-8, W3-F-15 |
| `contracts/examples/*` (16) and `acceptance/fixtures/contract/*` (2) | claims 171, 193; rejects 076, 122; appeals on 141, 236; `raw` `s72.001a`/`i10` against canonical output; decision.01 `net_cents` 0 | claims 169, 204; rejects 106, 114; appeals on 145, 210; `raw` equals the fixture's; decision.01 `net_cents` 7020; appeal.02 `units_correction` 2 | W3-F-3, W3-F-4, W3-F-5; renumbering. The ADJ-3 values of `adjudicated-claim.01` (18500 allowed, 3700, 14800) and `decision.02` (dismissed, `PLAN-301`, 0) are as before |
| `tests/data/test_provenance.py:146` size cap | 14,000,000; `data/` 13,644,115 bytes | 14,000,000; `data/` 13,638,025 bytes | unchanged: the data is 6,090 bytes smaller |
| `budget.json` | caps | unchanged | product code is untouched |
| Java tests (`./mvnw -o -q verify`), `libs/xlang-check` | | unchanged, green | `ZZM000000009` (R-22's test member) keeps 25000 met; `ZZM000000017` keeps 100000; `ZZM000000013` moved from 0 to 50000 and its R-23 test does not assert a payment |

No product test failed for a reason other than the data, so there is no ASK.

## 4. Commands and counts

```
bun tools/gen-plan.ts                                          wrote 13 files to data/plan
bun tools/gen-fixtures.ts --seed 1 --out data/fixtures         wrote 3 files
./lab run pipeline                                             intake 236 in, 227 out, 9 rejected; coding 227 in, 215 out, 12 rejected;
                                                               edits 215, 13 denied lines; adjudication 215, 18 denied lines; audit 215
bun tools/gen-expected.ts                                      wrote 6 files to data/expected
(contract examples rebuilt from out/ and data/expected, see section 6)
./lab test                                                     106 passed (libs, parts, tests/data); mvnw verify green; 37 passed (acceptance);
                                                               xlang-check: 16 of 16 examples byte-equal
bun test           (in tools)                                  86 pass, 0 fail
bun tools/gen-expected.ts --check                              data/expected matches the pipeline run
bun tools/gen-plan.ts --check; bun tools/gen-fixtures.ts --check   both match
```

Before the fix `bun test` was 75 pass and `./lab test` was green with 106 and 36 or 37 passed.

Independent replay of `out/audited.jsonl` (a scratch Python script, not committed): members whose summed `MEMB-201` exceeds what is left: none (before: 14).
G-3 (`acceptance/test_global.py`, and the identifier scan inside `gen-fixtures.test.ts`): green. Every shipped identifier is still a `ZZM` member ID or a fictional NPI.

## 5. The money after the fix

| | Review (before) | After |
|---|---:|---:|
| Billed | 29,225.03 | 35,944.46 |
| Allowed | 20,252.23 | 24,161.45 |
| **Plan paid** | 7,475.07 | **19,269.19** |
| **Plan paid, share of allowed** | 36.9 % | **79.8 %** (review target: more than half) |
| Plan paid, share of billed | 25.6 % | 53.6 % |
| Member share: deductible / coinsurance | 11,326.93 / 1,450.23 | 586.29 / 4,305.97 |
| Plan write-off: above fee schedule / denials | 1,884.21 / 7,088.59 | 3,732.51 / 8,050.50 |
| Claims that pay nothing, of 215 | 125 | 11 (all edge cases refused by a law, plus two claims wholly inside a deductible) |
| Members with claims and no plan payment | 15 of 38 | 1 of 40 |
| Priced lines billed under the fee | 148 of 295 | 67 of 293 |

## 6. For the owner, and what was not done

1. **`contracts/examples/` has no generator in the repo.** The 16 examples and the two files in `acceptance/fixtures/contract/` were rebuilt
   from the pipeline's own records by a one-off script (not committed): the hip claim and the `ZZ310` 4 + 3 claim at each stage, the lowest-ID
   INT-1 and COD-3 rejects, appeals `APL-2027-0001` and `0011` with their decisions (net = the corrected line's paid amount; dismissed is 0).
   `test_data_review_r1.py` and `libs/xlang-check` check the result against the fixtures, but a committed `tools/gen-examples.ts` would
   make the next regeneration repeatable. Not added: it was not asked for.
2. **Deviation from the review's wording:** the review says "full in-network deductible". For `QF-PLUS` that is 25000, which leaves 25000 to be
   charged again on every out-of-network claim (they may go out), so the met amount is 50000 for everyone (in-network deductible of `QF-STANDARD`,
   out-of-network deductible of `QF-PLUS`).
3. **`claims_with_findings`** counts the claims that carry at least one finding (9). Here it equals the sum of findings per claim; they differ only if a claim carried two findings.
4. **Example claim numbers moved** (171 to 169, 193 to 204, and so on). `ONTOLOGY.md` examples that name claims (W3-F-13, not in scope) were already wrong and are still wrong.
5. Not touched: W3-F-10 to W3-F-14 and W3-F-16 to W3-F-21. W3-F-15 is partly addressed (place of service spread per procedure); W3-F-16 is in `DATA.md` §10.1;
   W3-F-21: the `out/plan-APL-2027-0002/` copy is still left by `gen-expected.ts` (`out/` is git-ignored).
6. The review's claim 186 paragraph (W3-F-18, units-ceiling evidence resting on two claims after the appeal) still applies to claim 150 (APL-2027-0003).
