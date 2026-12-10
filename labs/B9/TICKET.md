# B9: Zero-limit service paid

- **Symptom**: a retired service whose unit limit is 0 passes the unit-limit edit and reaches pricing. It should be
  denied by the edit.
- **Law**: EDT-3 (`spec/ONTOLOGY.md`, section EDT-3): `limitFor(code, dos)` returns "no limit" only when the code has no
  row. A limit of 0 denies every unit.
- **Scope**: edits stage (Java).

## Evidence (real run of `./lab run pipeline` on `data/fixtures/claims.jsonl`)

| Claim | Line | Code | Units | Limit (`data/plan/unit_limits.csv`) | Edit result now | Edit result expected |
|---|---:|---|---:|---:|---|---|
| CLM-2026-000109 | 1 | ZZ900 | 1 | 0 | pass | deny, EDT-3, PLAN-112 |

Edit denials in the run: 12 now, 13 expected (`edits: claims=215 denied_lines=...`). The line is still not paid in this
data, because ZZ900 has no fee row and pricing denies it with `ADJ-2`/`PLAN-130`; a service with a fee would be paid.

Tests red: `Edt3MueTest.zeroIsALimitAndDateOfServiceLimitsSum` (`:40 line 1 status ==> expected: <deny> but was: <pass>`),
`test_p3_replay_matches_golden`.
