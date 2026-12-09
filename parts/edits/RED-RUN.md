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
