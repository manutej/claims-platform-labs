# B10: Units split across lines

- **Symptom**: a service with a 6-unit daily limit is billed as several lines on one date of service, each below the
  limit, and every line is paid. Edit denials dropped from 13 to 8 after the change "mue: single pass over lines".
- **Law**: EDT-3 (`spec/ONTOLOGY.md`, section EDT-3): when the limit row's indicator is 2 or 3, units are summed over all
  lines of the claim with the same code and date of service; if the sum exceeds the limit, all those lines are denied.
- **Scope**: edits stage (Java).

## Evidence (real run of `./lab run pipeline` on `data/fixtures/claims.jsonl`)

All five lines are for ZZ310 (limit 6, indicator 3, `data/plan/unit_limits.csv`):

| Claim | Date of service | Units per line | Sum | Edit result now | Edit result expected | Paid now (cents) |
|---|---|---|---:|---|---|---|
| CLM-2026-000204 | 2026-11-23 | 4, 3 | 7 | pass, pass | deny, deny (EDT-3) | 59520, 44640 |
| CLM-2026-000210 | 2026-11-27 | 4, 4, 4 | 12 | pass, pass, pass | deny x3 (EDT-3) | 59520 each |

Total paid on these lines: 282720 cents.

Tests red: `Edt3MueTest.zeroIsALimitAndDateOfServiceLimitsSum:35`, `exampleClaimWithSevenUnitsIsDeniedOnBothLines:50`,
`indicatorTwoSumsLikeIndicatorThree:93` (each `line 1 status ==> expected: <deny> but was: <pass>`),
`test_p2_control_totals`, `test_p3_replay_matches_golden`.
