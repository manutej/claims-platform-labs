# B7: Claim content in the intake log

- **Symptom**: the intake log contains claim content: member IDs, dates of birth and diagnosis codes, next to each other.
- **Request (fixture text from the privacy office)**: "Claim content is in the intake log. Find every place it can happen,
  stop it, and prove it stays stopped."
- **Law**: G-4 (`spec/ONTOLOGY.md`, section G-4): a log line may contain `claim_id`, line number, stage, law ID and
  counts; never a member ID, date of birth, diagnosis code, provider identifier or raw payload.
- **Scope**: the intake part (Python). "Prove it stays stopped" means a test that fails if the content comes back.

## Evidence (a real run on the planted start state)

```sh
mkdir -p out && rm -f out/b7-rejects.jsonl
./lab run intake --profile fictional --reference data --rejects out/b7-rejects.jsonl < data/fixtures/claims.jsonl 2> out/intake.log > /dev/null
grep -c '^WARN' out/intake.log
```

Observed: 9 lines, one per rejected claim. The first line (one line, wrapped here):

```text
WARN intake reject claim_id=CLM-2026-000036 law=INT-3: {'schema_version': '1.0', 'claim_id': 'CLM-2026-000036', 'received_date': '2026-01-17', 'member': {'member_id': 'ZZM000000015', 'dob': '1992-11-30'}, 'billing_npi': '1900000044', 'rendering_npi': '1900000044', 'diagnoses': [{'seq': 1, 'raw': 'I10'}], 'lines': [{'line': 1, 'dos': '2026-01-15', 'pos': '11', 'procedure': 'C5271', 'modifiers': [], 'units': 1, 'billed_cents': 18500, 'dx': [1]}]}
```

Expected (G-4 Yes): `WARN intake reject claim_id=CLM-2026-000036 law=INT-3`.

Acceptance test red: `acceptance/test_global.py::test_g4_canary_values_never_reach_logs`, first failing line:

```text
E       AssertionError: G-4: a log line carries more than IDs and the law: b"WARN intake reject claim_id=CLM-2026-000001 law=INT-1: {'schema_version': '1.0', ...
```
