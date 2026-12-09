# B11: Last-day claims denied

- **Symptom**: three claims are denied for timely filing (`PLAN-129`). Each arrived on the last allowed day, exactly one
  year after the date of service.
- **Law**: ADJ-1 (`spec/ONTOLOGY.md`, section ADJ-1): a line is timely when `received_date <= DOS plus one calendar year`.
  29 February plus one year is 28 February.
- **Scope**: adjudication stage (Java).

## Evidence (real run of `./lab run pipeline` on `data/fixtures/claims.jsonl`)

Lines now denied `ADJ-1`, `PLAN-129`, with the date of service and the received date:

| Claim | Line | Code | Date of service | Received | Paid now | Paid expected (cents) |
|---|---:|---|---|---|---:|---:|
| CLM-2026-000142 | 1 | ZZ201 | 2025-10-19 | 2026-10-19 | 0 | 13440 |
| CLM-2026-000142 | 2 | A4550 | 2025-10-19 | 2026-10-19 | 0 | 3680 |
| CLM-2026-000143 | 1 | ZZ123 | 2025-10-20 | 2026-10-20 | 0 | 9720 |
| CLM-2026-000154 | 1 | ZZ101 | 2025-10-27 | 2026-10-27 | 0 | 8640 |

Unpaid in total: 35480 cents.

Tests red: `Adj1TimelyFilingTest.anniversaryDayIsTimelyNextDayIsLate:27`
(`ADJ-1 Yes: received on the anniversary of the DOS is timely, so PLAN-129 must not appear`),
`test_p2_control_totals`, `test_p3_replay_matches_golden`.
