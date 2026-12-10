# B5 solution (instructor only)

Defect (planted in `start.patch`): `age_on()` in `parts/coding/src/claims_coding/age.py` returns
`(dos - dob).days // 365`. A member born 2008-11-20 is 6573 days old on 2026-11-19, which gives 18 where COD-5 gives 17,
so 17-year-olds in their last days are refused as over the pediatric range (0 to 17).

## Reference fix

```diff
-    return (date.fromisoformat(dos) - date.fromisoformat(dob)).days // 365
+    born, served = date.fromisoformat(dob), date.fromisoformat(dos)
+    before_birthday = (served.month, served.day) < (born.month, born.day)
+    return served.year - born.year - before_birthday
```

Observed after the fix: `test_cod5_age_boundaries_and_leap_day` passes; `labs/B5/well-child.jsonl` rejects only `CLM-2026-000903`.
Why the 29 February rule needs no extra code: on a common year 02-29 sorts after 02-28 and before 03-01, so the birthday counts on 1 March.

## Plausible wrong fix

- `int(days / 365.25)`: fixes `CLM-2026-000901` but gives 17 for 2008-11-20 to 2026-11-20 (6574 days, 17.9986), so the 18th
  birthday is not rejected. Observed: `test_cod5_age_boundaries_and_leap_day` red at `assert age_on("2008-11-20", "2026-11-20") == 18`.
- Editing the test, `age_edits.tsv` or the ranges: protected paths or the COD-5 test catch this.

Note: the full-fixture pipeline (`./lab run pipeline`) is identical with and without the defect (no fixture claim is on a
birthday boundary), so `test_p3_replay_matches_golden` is green on the start state; it is in `lab.json` only as a regression guard.
