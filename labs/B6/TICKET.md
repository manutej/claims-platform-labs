# B6: Second-side claims rejected as duplicates

- **Symptom**: claims for the same service on the other side of the body are rejected at intake as duplicates
  (`INT-2`). The provider is paid for the right side and not for the left.
- **Law cited by the reject**: INT-2 (`spec/ONTOLOGY.md`, section INT-2).
- **Scope**: intake only. There is no instruction file for intake; read the code and the law.

## Evidence (a real run of `./lab run pipeline` on `data/fixtures/claims.jsonl`, 236 claims, planted start state)

Count of rejects by law (`grep -o '"law":"[A-Z0-9-]*"' out/rejects.jsonl | sort | uniq -c`):

| Law | Before | Now |
|---|---:|---:|
| INT-1 | 3 | 3 |
| INT-2 | 2 | 6 |
| INT-3 | 4 | 4 |

Intake now rejects 13 claims, not 9: `claims-intake` keeps 223 of 236, not 227.

Sample (claim `CLM-2026-000086`: member `ZZM000000019`, procedure `ZZ120`, modifier `RT`, date of service 2026-05-17;
the same member has `CLM-2026-000078` with `ZZ120` and modifier `LT`, which was accepted):

```json
{"claim_id":"CLM-2026-000086","law":"INT-2","reason":"INTK-002","schema_version":"1.0","stage":"intake"}
```

Other newly rejected claims: `CLM-2026-000095`, `CLM-2026-000163`, `CLM-2026-000218`.

Tests red: `acceptance/test_intake.py::test_int2_duplicate_key_includes_modifier_and_provider`,
`acceptance/test_pipeline.py::test_p1_conservation`, `test_p2_control_totals`, `test_p3_replay_matches_golden`, and the
visible `parts/intake/tests/test_cli_smoke.py::test_cli_runs_on_fixture_slice_and_exits_zero`.
