# B8 solution (instructor only)

Defect (planted in `start.patch`): `PtpEdit.bypassLifts` in `parts/edits/src/main/java/lab/claims/edits/PtpEdit.java`
returns `bypassModifierPresent` and no longer asks `pair.allowsBypass()`, so any bypass modifier lifts any pair
(indicator 0 and indicator 9 included). EDT-2 says only indicator 1 may be lifted.

## Reference fix

```diff
-        return bypassModifierPresent;
+        return pair.allowsBypass() && bypassModifierPresent;
```

Observed: red on the start state (`Edt2ModifierTest.bypassRequiresIndicatorOne:36`, `indicatorNineGrantsNothing:78`,
`test_p2_control_totals`, `test_p3_replay_matches_golden`); green after the reverse patch.

## Plausible wrong fixes (not run; reasoned from the tests)

- Editing `Edt2ModifierTest` or `ptp_pairs.csv`: protected paths.
- Using `pair.indicator() != 0`: lifts indicator 9; `indicatorNineGrantsNothing` stays red.
- Changing the denial label instead of the lift: `Edt2ModifierTest` still sees `pass`.

Note: the existing `Edt1PtpTest` and `S3EditsToAdjudicationTest` stay green on the start state; they are regression guards in `lab.json`.
