# B8: Paid on never-bypass pairs

- **Symptom**: an audit asks why column-two services on never-bypass pairs were paid. Two lines carry a bypass
  modifier (`XS`, `XU`) and were paid although their pair does not allow a bypass.
- **Law**: EDT-2 (`spec/ONTOLOGY.md`, section EDT-2): a column-two denial is lifted only when the pair's modifier
  indicator is 1 and a bypass modifier is present. Indicator 0 is never bypassed; indicator 9 grants nothing.
- **Scope**: edits stage (Java). Coding, adjudication and audit are not the problem.

## Evidence (real run of `./lab run pipeline` on `data/fixtures/claims.jsonl`, 215 claims reach edits)

Lines whose column-two denial was lifted. Pair indicators are from `data/plan/ptp_pairs.csv`:

| Claim | Line | Code | Modifier | Pair (indicator) | Edit result now | Edit result expected | Paid now (cents) |
|---|---:|---|---|---|---|---|---:|
| CLM-2026-000001 | 2 | ZZ151 | XU | ZZ150/ZZ151 (9) | pass | deny, EDT-2, PLAN-111 | 6720 |
| CLM-2026-000085 | 2 | ZZ121 | XS | ZZ120/ZZ121 (0) | pass | deny, EDT-2, PLAN-111 | 14770 |

Total paid on those two lines: 21490 cents. Edit denials in the run: 11 now, 13 expected
(`edits: claims=215 denied_lines=...`). Reproduce one line: `grep CLM-2026-000085 out/edited.jsonl`.

Tests red: `Edt2ModifierTest.bypassRequiresIndicatorOne` and `indicatorNineGrantsNothing`
(`line 2 status ==> expected: <deny> but was: <pass>`), `test_p2_control_totals`, `test_p3_replay_matches_golden`.
