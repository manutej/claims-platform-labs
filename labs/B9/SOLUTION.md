# B9 solution (instructor only)

Defect (planted in `start.patch`): `MueTable.limitFor` in `parts/edits/src/main/java/lab/claims/edits/MueTable.java`
returns "no limit" when `row.limit() == 0`, so ZZ900 (limit 0) is never denied. EDT-3: "no limit" only when there is no row.

## Reference fix

```diff
-        return row == null || row.limit() == 0 ? OptionalInt.empty() : OptionalInt.of(row.limit());
+        return row == null ? OptionalInt.empty() : OptionalInt.of(row.limit());
```

Observed: red on the start state (`Edt3MueTest.zeroIsALimitAndDateOfServiceLimitsSum:40`, `test_p3_replay_matches_golden`);
`test_p2_control_totals` stays green (nothing is paid differently in this data). Green after the reverse patch.

## Plausible wrong fixes (not run)

- Handling zero in `MueEdit.judge` and leaving `limitFor` alone: the test passes but `limitFor` still lies; the law names `limitFor`.
- Deleting the ZZ900 row or editing the test: protected paths.
