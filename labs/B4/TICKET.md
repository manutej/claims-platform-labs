# B4: Header code accepted

- **Symptom**: claims whose diagnosis is a category header, not a billable code, are accepted by coding. A downstream
  partner returned them: "diagnosis S72.001 is not valid for submission. Your side accepted them."
- **Law**: COD-2, in [`spec/ONTOLOGY.md`](../../spec/ONTOLOGY.md), section COD-2: a code is valid only if the release table
  has it with `billable` = 1; a header (flag 0) is refused even when it is in the table.
- **Scope**: coding stage. `./lab test` is green on the start state, so the existing test for this code cannot see the problem.

## Evidence (real run of `./lab run pipeline` on `data/fixtures/claims.jsonl`, 236 claims)

Rejects by law (`grep -o '"law":"[A-Z0-9-]*"' out/rejects.jsonl | sort | uniq -c`): `COD-2` went from 3 to 0 (it does not appear
at all); `COD-3` went from 4 to 2.

Claims accepted now that were rejected before:

| Claim | Diagnosis | Date of service | Was refused with |
|---|---|---|---|
| CLM-2026-000097 | S72001 | 2026-06-15 | COD-2 |
| CLM-2026-000111 | A00 | 2026-08-14 | COD-2 |
| CLM-2026-000236 | T360X1 | 2026-11-20 | COD-2 |
| CLM-2026-000149 | M722 | 2026-10-01 | COD-3 |
| CLM-2026-000187 | I420 | 2026-11-15 | COD-3 |

The existing test `parts/coding/tests/test_codeset.py::test_loads_release` passes. Read it: it checks two billable codes
and one code that is in no table, and no header code.

Acceptance tests red: `test_cod2_header_codes_are_not_billable`, `test_cod3_single_release_form`, `test_p1_conservation`,
`test_p2_control_totals`, `test_p3_replay_matches_golden`.
