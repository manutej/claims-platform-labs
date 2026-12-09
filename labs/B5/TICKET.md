# B5: Well-child visits for 17-year-olds rejected as an age conflict

- **Symptom**: routine child health examinations (`Z00129`, pediatric age list) are rejected at the coding stage with
  `COD-5` (reason `CODE-012`) for members who are still 17. The rejected visits all fall in the last days before the
  18th birthday.
- **Law cited by the reject**: COD-5 (`spec/ONTOLOGY.md`, section COD-5).
- **Scope**: coding stage only.
- **Attached input**: `labs/B5/well-child.jsonl`, three coding-stage claims, all `Z00129`, all fictional:

| Claim | Date of birth | Date of service | Age by COD-5 | Correct result |
|---|---|---|---:|---|
| `CLM-2026-000901` | 2008-11-20 | 2026-11-19 | 17 | accepted |
| `CLM-2026-000902` | 2008-02-29 | 2026-02-28 | 17 | accepted |
| `CLM-2026-000903` | 2008-11-20 | 2026-11-20 | 18 | rejected with `COD-5` |

## Evidence (a real run on the planted start state)

```sh
mkdir -p out && rm -f out/b5-rejects.jsonl
./lab run coding --reference data --rejects out/b5-rejects.jsonl < labs/B5/well-child.jsonl > out/b5-coded.jsonl
cat out/b5-rejects.jsonl
```

Observed: exit 0, no claim accepted, three rejects:

```json
{"claim_id":"CLM-2026-000901","law":"COD-5","reason":"CODE-012","schema_version":"1.0","stage":"coding"}
{"claim_id":"CLM-2026-000902","law":"COD-5","reason":"CODE-012","schema_version":"1.0","stage":"coding"}
{"claim_id":"CLM-2026-000903","law":"COD-5","reason":"CODE-012","schema_version":"1.0","stage":"coding"}
```

Expected: `CLM-2026-000901` and `CLM-2026-000902` accepted, only `CLM-2026-000903` rejected.

Acceptance test red: `acceptance/test_coding.py::test_cod5_age_boundaries_and_leap_day`, first failing line:

```text
>       assert age_on("2008-11-20", "2026-11-19") == 17
E       AssertionError: assert 18 == 17
```

The nine-line summary run (`./lab run pipeline`) does not show the defect: no fixture claim sits on a birthday boundary.
That is why the attached file exists.
