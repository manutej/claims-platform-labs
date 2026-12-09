# parts/edits RED run (Wave 2, EDT-1 to EDT-3)

**Command:** `./mvnw -o -q -pl parts/edits -am test -Dsurefire.failIfNoSpecifiedTests=false`
(`-am` is needed: without it, offline Maven cannot resolve the sibling `contract-java` artifact.)

**Revision:** 781cd5e (test sources are uncommitted on top of it).

**Counts:** collected 19, passed 1, failed 18, errors 0, skipped 0.

The one pass is the skeleton `VersionTest`. Every failure is an `AssertionFailedError` raised by the test-side seam
(`EditsSeam`), which looks up `lab.claims.edits.EditsCli` by reflection. No test fails to compile or to load.

## Failure lines (one per test)

- `Edt1PtpTest.columnTwoDeniedOnlyWhileActive`: `lab.claims.edits.EditsCli is not built yet: the edits stage has no entry point (EDT-1 to EDT-3 red)`
- `Edt1PtpTest.deletionDateItselfIsStillActive`: same message
- `Edt1PtpTest.pairIsActiveOnlyOnItsOneDay`: same message
- `Edt1PtpTest.columnTwoBilledAloneIsNotDenied`: same message
- `Edt1PtpTest.denialFollowsColumnTwoWhateverTheLineOrder`: same message
- `Edt2ModifierTest.bypassRequiresIndicatorOne`: same message
- `Edt2ModifierTest.modifierOnEitherLineBypasses`: same message
- `Edt2ModifierTest.modifierOutsideTheListDoesNotBypass`: same message
- `Edt2ModifierTest.indicatorNineGrantsNothing`: same message
- `Edt2ModifierTest.bypassIsIrrelevantWhenNoPairIsActive`: same message
- `Edt3MueTest.zeroIsALimitAndDateOfServiceLimitsSum`: same message
- `Edt3MueTest.exampleClaimWithSevenUnitsIsDeniedOnBothLines`: same message
- `Edt3MueTest.unitsEqualToTheLimitPass`: same message
- `Edt3MueTest.sameCodeOnDifferentDatesIsNotSummed`: same message
- `Edt3MueTest.indicatorOneJudgesEachLineAlone`: same message
- `Edt3MueTest.indicatorTwoSumsLikeIndicatorThree`: same message
- `Edt3MueTest.codeWithoutRowHasNoLimit`: same message
- `EditsCliSmokeTest.runsOnFixtureSliceAndExitsZero`: `EditsCli must exit 0 on the fixture slice` (child JVM: `ClassNotFoundException: lab.claims.edits.EditsCli`, exit 1)

## ASK list

1. **Java entry point is not fixed by the spec.** ARCHITECTURE §6 names the classes (`EditsCli`, `PtpTable`, `PtpEdit`,
   `MueTable`, `MueEdit`) but no signature. The tests assume `EditsCli.editClaim(String codedClaimJson, Path planDir)`
   returning one edited-claim JSON string. Owner to rule the signature before green.
2. **CLI argument form is not fixed.** The smoke test assumes positional `<coded.jsonl> <plan dir> <edited.jsonl>`.
3. **EDT-2 denial label: law text and No example disagree.** EDT-2's Law says a column-two denial is "under EDT-1" and
   is lifted only by a bypass. Its No example (`ZZ120`/`ZZ121`, indicator 0, `XS` on `ZZ121`) says the same denial is
   labelled EDT-2. DATA.md §7.3 rules "EDT-2 when a bypass modifier is on either line, EDT-1 otherwise", but ONTOLOGY is
   not amended. Per the cell rule, the tests assert only that the line is denied and names a law, in
   `bypassRequiresIndicatorOne` (No half) and `indicatorNineGrantsNothing`. Owner to amend EDT-2 or accept §7.3.
4. **Cross-claim scope for EDT-1 pairs and EDT-3 sums is unspecified.** The laws say "same member, same DOS", and G-5
   makes a stage's output depend only on its input record. The spec does not say whether a pair or a unit sum can span
   two claims. DATA.md §9 (edge rows) mentions "three claims from one provider with ZZ310 over 6 units". The tests cover
   only lines within one claim, which is what the Yes/No examples show. No test asserts the cross-claim case.

## Notes

- Expected values: each comment names its source (law ID with its Yes/No, a `data/plan` row, `reason_codes.csv` line,
  or `contracts/examples` file). Reason codes: PLAN-110 (EDT-1), PLAN-112 (EDT-3); PLAN-111 is referenced in the
  reason table but is not asserted, because of ASK 3.
- Input for the EDT-3 example test is `contracts/examples/coded-claim.02.json`, read from disk.
- The smoke slice is the two committed coded-claim examples, because `data/expected/coded.jsonl` is built in wave 3.

## Post-rulings (WAVE2-RULINGS.md, a25a69b)

**Command:** `./mvnw -o -q -pl parts/edits -am verify -Dsurefire.failIfNoSpecifiedTests=false`

**Revision:** HEAD 052ad15 (a WIP snapshot by another agent that already contains an intermediate state of these
edits). The post-ruling changes are uncommitted on top of it. Nothing committed by this pass.

**Counts:** collected 21, passed 1 (`VersionTest`), failed 20, errors 0, skipped 0. No compilation errors. Every failure
is an `AssertionFailedError`.

**Changes applied from the rulings:**
- R-14 confirmed the entry point `EditsCli.editClaim(String, Path)`. `EditsSeam` already matches it and no longer calls
  itself an ASK. `EditsSeam.assertDenied` is deleted.
- R-15 rewrote `EditsCliSmokeTest` to `EditsCli --plan <data/plan>`, stdin to stdout, with stderr kept separate. The
  oracle is `contracts/examples/edited-claim.01.json` and `.02.json` (R-39), compared exactly.
- R-16 `Edt2ModifierTest`: `bypassRequiresIndicatorOne` (No half) and `indicatorNineGrantsNothing` now assert
  `EDT-2`, `PLAN-111`. Added the column-one case: `ZZ120` with `XS`, `ZZ121` plain, DOS 2026-11-11, line 2 is `EDT-2`,
  `PLAN-111`.
- R-35 `Edt1PtpTest`: added `pairDenialIsJudgedBeforeTheUnitLimit` and `chainedPairsDenyEachColumnTwo`.
- R-17 needs no test change. The four ASKs are closed (R-14 to R-17). No ruling conflicts with a test or a data row.

**Why each test is red** (every product-facing test fails on the missing entry point; the smoke test fails on its exit code):
- `EditsCliSmokeTest.stdinToStdoutMatchesTheGoldenEditedClaimsAndExitsZero`: exit 1 from the child JVM,
  `ClassNotFoundException: lab.claims.edits.EditsCli`, so `expected: <0> but was: <1>`.
- The other 19 law tests (Edt1PtpTest 7, Edt2ModifierTest 5, Edt3MueTest 7): `lab.claims.edits.EditsCli is not built
  yet: the edits stage has no entry point (EDT-1 to EDT-3 red)`, raised by `EditsSeam` at the entry-point lookup,
  which is an assertion.
- Failures by class: Edt1PtpTest 7 of 7, Edt2ModifierTest 5 of 5, Edt3MueTest 7 of 7, EditsCliSmokeTest 1 of 1.
  The skeleton `VersionTest` passes (1 of 1). Total 20 failed, 21 collected.

## Green run

**Command:** `./mvnw -o -q -pl parts/edits -am verify` (exit 0, quiet).

**Revision:** HEAD 9f6d9c3 with the product code uncommitted on top (red revision 65daa47). Nothing committed by this pass.

**Counts:** collected 21, passed 21, failed 0, errors 0, skipped 0 (Edt1PtpTest 7, Edt2ModifierTest 5, Edt3MueTest 7,
EditsCliSmokeTest 1, VersionTest 1). No test, acceptance, spec, data or contract file was edited by this pass.

**Other gates:** `sh libs/xlang-check/check.sh` passes (16 of 16 examples byte-equal). `./lab test`: Python 106 passed;
the only Java failures are the adjudication lane's red tests (not built yet), none in edits.

**Budget:** `bun tools/budget.ts`: `parts/edits 263 / 550`, total 1154 / 5000 at the time of the run; passes.

**Code map** (each decision is one method under 40 lines, law ID in its Javadoc): `PtpTable` (EDT-1 active window,
EDT-2 bypass list), `PtpEdit` (EDT-1/EDT-2 verdict and label), `MueTable` (`limitFor`, EDT-3), `MueEdit` (EDT-3 sums),
`EditsCli` (R-14 `editClaim`, R-15 CLI, R-35 order, R-38 `TABLES_VERSION`), `PlanCsv` (table reader).

**Decisions not fixed by a ruling (no test or law conflict, so no ASK):** `MueTable.limitFor` ignores `dos` because
`unit_limits.csv` has no dates. When one column-two line has several column-one partners, the denial stands if any
pairing is not lifted by a bypass.
