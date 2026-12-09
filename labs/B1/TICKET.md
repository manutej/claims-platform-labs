# B1: Fracture and poisoning claims rejected as not valid

- **Symptom**: since the last release, claims with a fracture or poisoning diagnosis are rejected at the coding stage
  with `COD-2` (reason `CODE-010`, "not billable"). Providers say the codes are real and were accepted before.
- **Law cited by the reject**: COD-2 (`spec/ONTOLOGY.md`, section COD-2). The reject names COD-2; the cause may be
  upstream of the function that raised it.
- **Scope**: coding stage only. Intake, edits, adjudication and audit are not the problem.

## Evidence (from a real run of `./lab run pipeline` on `data/fixtures/claims.jsonl`, 236 claims)

Count of rejects by law (`grep -o '"law":"[A-Z0-9-]*"' out/rejects.jsonl | sort | uniq -c`):

| Law | Before the release | Now |
|---|---:|---:|
| COD-2 | 3 | 57 |
| COD-3 | 4 | 4 |
| COD-4 | 2 | 1 |
| COD-5 | 3 | 3 |

Sample reject line (claim `CLM-2026-000009`, diagnosis as submitted: `S7001XA`):

```json
{"claim_id":"CLM-2026-000009","law":"COD-2","reason":"CODE-010","schema_version":"1.0","stage":"coding"}
```

Acceptance tests red after the release: `test_cod1_seventh_character_and_placeholder_preserved`,
`test_p1_conservation`, `test_p3_replay_matches_golden`.
