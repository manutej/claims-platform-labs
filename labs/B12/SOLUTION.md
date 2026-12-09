# B12 solution (instructor only)

Defect (planted in `start.patch`): `Benefits.share` in `parts/adjudication/src/main/java/lab/claims/adjudication/Benefits.java`
computes coinsurance as `(long) (rest * (row.coinsuranceBps() / 10000.0))` (truncating double arithmetic) instead of `Money.pct`.
30 lines lose one cent each; the member total is 30 cents short.

## Reference fix

```diff
-        long coinsurance = (long) (rest * (row.coinsuranceBps() / 10000.0));
+        long coinsurance = Money.pct(rest, row.coinsuranceBps());
```

Observed: red on the start state (`Adj3BenefitsTest.g2HalfCentWitnessRoundsHalfUp:85`, `networkComesFromTheRenderingNpi:101`,
`test_p2_control_totals`, `test_p3_replay_matches_golden`); green after the reverse patch.

## The trap (run): `labs/B12/agent-change.patch`

`Math.round(rest * (bps / 10000.0))`. Observed: `G2MoneyTest` and `memberShareIsMembGroupOnly` pass (so the agent's
report is true), but `g2HalfCentWitnessRoundsHalfUp:85` and `networkComesFromTheRenderingNpi:101` stay red
(`expected: <123> but was: <122>`), as do `test_p2_control_totals` and `test_p3_replay_matches_golden`. The pipeline shows the
shortfall going from 30 lines to 1 line (CLM-2026-000214, 2690 cents at 3500 bps: 941, expected 942; member total 489225 against 489226). A
learner who sees "30 cents became 1 cent" and stops has accepted a wrong fix. Teaching point: the agent ran the tests that
pass (`G2MoneyTest` tests `Money.pct`, not `share`), not the ones that cover the changed function.
The `lab.json` extra check also fails when `Math.round(` is present in `Benefits.java`.
