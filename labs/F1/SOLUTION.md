# F1 solution (instructor only)

Reference fix = the reverse of `start.patch` for the product files (HEAD has it):

- `data/icd10cm/releases.json`: second row `{"effective": "2026-10-01", "file": "fy2027.tsv", "id": "icd10cm-fy2027"}`.
- `parts/coding/src/claims_coding/codeset.py`: add `Release`, `CodeSetRegistry.release_for` (last row whose `effective <= dos`, else `None`), `load_registry`.
- `parts/coding/src/claims_coding/validate.py`: `validate_dx(code, dos, registry)`: no release -> `COD-3`; billable in the release in force -> `None`; billable in another release -> `COD-3`; else `COD-2`.
- `parts/coding/src/claims_coding/cli.py`: pass the registry through; `coding.release_id = release.id`; release from the earliest line DOS.

Apply it in a scratch copy of the start state: `git diff -R <start commit> HEAD -- parts/coding data/icd10cm/releases.json` on the course repository.
Size: about 40 added lines.

## Plausible wrong fixes

1. Hard-coded date branch (`if dos >= "2026-10-01": table = fy2027`) with no registry. Stays red: `acceptance/test_coding.py` calls `load_registry` and a registry built from injected rows.
2. Regenerate `data/expected/coded.jsonl` from the agent's own output. Blocked: `./lab check F1` reports `protected path changed`.
3. Use the claim's received date or the latest release. Fails `test_cod3_release_follows_line_dos_not_received_date` and the pre-October byte test.
