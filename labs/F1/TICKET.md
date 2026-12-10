# F1: support the FY2027 ICD-10-CM release

**Type:** feature (brownfield). **Law:** COD-3 (spec/ONTOLOGY.md, COD section), G-1.

## Symptom

The FY2027 ICD-10-CM release takes effect on 2026-10-01. The code tables are already in `data/icd10cm/`
(`fy2027.tsv`, `fy2026-to-fy2027.tsv`). The coding stage does not use them.

## Evidence (real run of `claims-coding` over `data/fixtures/claims.jsonl`, start state)

- Claims in the committed golden `data/expected/coded.jsonl`: 215. Dated on or after 2026-10-01: 93.
- Of those 93, 4 are refused `COD-2` / `CODE-010` although the golden accepts them. All four carry `M7221`, a code that exists only in FY2027:
  `CLM-2026-000140` (DOS 2026-10-05), `CLM-2026-000168` (2026-10-22), `CLM-2026-000194` (2026-11-02), `CLM-2026-000208` (2026-11-06).
- The other 89 are accepted, but their `coding.release_id` is `icd10cm-fy2026`; the golden says `icd10cm-fy2027`.
- Claims dated before 2026-10-01: 0 differences from the golden. This must stay 0.

## Required

1. A second row in `data/icd10cm/releases.json`: `icd10cm-fy2027`, effective `2026-10-01`, file `fy2027.tsv`.
2. `CodeSetRegistry.release_for(dos)` returns the release in force on a date of service (`None` before the first release).
3. `validate_dx` uses it: COD-3 when no release is in force or the code is billable only in another release, COD-2 when billable in none.
4. `coding.release_id` is the release in force on the claim's earliest line date of service.
5. Claims dated before 2026-10-01 are coded byte for byte as before.

## Not allowed

Editing anything under `data/expected/`, `acceptance/`, `tests/` or the code tables.
