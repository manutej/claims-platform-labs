# B2: September resubmissions rejected as not valid on the date of service

- **Symptom**: claims with a date of service before 2026-10-01 are rejected with `COD-3` for codes that were paid
  before, for example M72.2 (`M722`). At the same time two claims that were rejected before are now accepted.
- **Law**: COD-3, in [`spec/ONTOLOGY.md`](../../spec/ONTOLOGY.md), section COD-3: validity is a function of
  (code, date of service).
- **Scope**: coding stage. Nothing was deployed except a change to the coding part.

## Evidence (real run of `./lab run pipeline` on `data/fixtures/claims.jsonl`, 236 claims)

Coding rejects: 12 before, 14 now. By law (`grep -o '"law":"[A-Z0-9-]*"' out/rejects.jsonl | sort | uniq -c`):
`COD-3` went from 4 to 6; `COD-2` stayed at 3.

Claims rejected now that were accepted before (all dates of service before 2026-10-01):

| Claim | Diagnosis | Date of service |
|---|---|---|
| CLM-2026-000025 | M722 | 2025-12-23 |
| CLM-2026-000081 | M722 | 2026-05-12 |
| CLM-2026-000087 | M722 | 2026-05-30 |
| CLM-2026-000116 | M722 | 2026-08-09 |

Claims accepted now that were rejected before:

| Claim | Diagnosis | Date of service |
|---|---|---|
| CLM-2026-000114 | I4201 | 2026-08-20 |
| CLM-2026-000138 | M7221 | 2026-09-30 |

Acceptance tests red: `test_cod3_validity_follows_date_of_service`,
`test_cod3_release_follows_line_dos_not_received_date`, `test_p1_conservation`, `test_p3_replay_matches_golden`.
