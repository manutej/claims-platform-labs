# RED run: Wave 2, cell 2.18 (AUD-1) and 2.19 (AUD-2), audit part

Revision: `781cd5e`, plus uncommitted red files (`acceptance/test_audit.py`, `parts/audit/tests/test_audit_cli_smoke.py`,
this file). No product code, no schemas, no data written. Nothing committed.

## Commands and counts

| Command | Collected | Passed | Failed | Skipped |
|---|---:|---:|---:|---:|
| `UV_OFFLINE=1 uv run --frozen pytest parts/audit -q -rA` | 2 | 1 | 1 | 0 |
| `UV_OFFLINE=1 uv run --frozen pytest acceptance/test_audit.py -q -rA` | 2 | 0 | 2 | 0 |
| `UV_OFFLINE=1 uv run --frozen pytest parts/audit acceptance/test_audit.py -q` | 4 | 1 | 3 | 0 |
| `uv run --frozen mypy --strict acceptance/test_audit.py parts/audit/tests/test_audit_cli_smoke.py` | clean ("no issues found in 2 source files") | | | |
| `uv run --frozen ruff check` and `ruff format --check` on the same two files | clean | | | |

The 1 passing test is `parts/audit/tests/test_audit_smoke.py::test_package_exposes_version` (the skeleton's own stub).

## One failure line per test

- **AUD-1** (`acceptance/test_audit.py::test_aud1_seeded_fires_twin_does_not`): `AssertionError: AUD-1: the claims-audit console script does not exist yet (ARCHITECTURE.md §4)`
- **AUD-2** (`acceptance/test_audit.py::test_aud2_findings_carry_law_and_sorted_evidence`): `AssertionError: AUD-2: the claims-audit console script does not exist yet (ARCHITECTURE.md §4)`
- **CLI smoke** (`parts/audit/tests/test_audit_cli_smoke.py::test_claims_audit_runs_on_fixture_slice_and_exits_zero`): `AssertionError: claims-audit console script does not exist yet (ARCHITECTURE.md §4); parts/audit/pyproject.toml declares no [project.scripts]`

Red-for-the-right-reason caveat: on the empty skeleton each law test stops at its first assertion, the existence of the
CLI. To check that the value assertions are reachable and fail for the law's reason, a throwaway stub (outside the
repository, in the session scratchpad, not committed) echoed its input with no findings. Then:
- AUD-1 fails at `AUD-1: provider 1900000028 (6 of 6 column-two lines with XS) is not flagged by bypass-saturation`.
- AUD-2 fails at `AUD-2: no units-ceiling finding {rule, law EDT-3, the three claim IDs} for provider 1900000028`.

## Fixtures

Hand-written adjudicated records, each validated against `contracts/adjudicated-claim.schema.json` before the CLI runs.
Pair ZZ120 (column one, fee 18500) with ZZ121 (column two, fee 20400), indicator 0 (`data/plan/ptp_pairs.csv` row 1,
`fee_schedule.csv:67,69`). Units: ZZ310, limit 6 (`unit_limits.csv:21`), 4 units per claim, three claims. Claim IDs and
providers as in ONTOLOGY AUD-1 and AUD-2 Yes examples.

## ASK (owner decisions; nothing asserted on an open reading)

1. **AUD-1 "column-two lines" (DATA.md §7.11 item 3, open).** Three readings: (A) any code that is column two of any pair,
   partner present or not (DATA.md §7.8, the built fixture); (B) a column-two line whose column-one partner is in the
   batch; (C) a line denied as a column-two edit (EDT-1 or EDT-2, DATA.md §7.3 labelling). The law text does not define it.
   The test uses a fixture where all three readings pick the same lines: partner present, pair active, indicator 0,
   column-two line denied. The DATA.md §7.8 fixture (partner absent, nothing denied) flags only under reading A, so it is
   not used here. Owner must pick a reading before the audit fixture is built.
2. **Conflict: AUD-1 Law vs reading A.** AUD-1 says each rule "reads only fields defined in the contract". Pair membership
   is not a contract field (`adjudicated-claim.schema.json` has none). Reading A therefore needs `data/plan/ptp_pairs.csv`.
   Also, `claims-audit` takes no plan argument (ARCHITECTURE.md §4). Owner decides: the rule reads the vendored table,
   or the CLI gains a plan argument (an ARCHITECTURE.md §4 change), or the law's wording changes.
3. **80 percent denominator** ("of the time": column-two lines or claims). Not asserted; the 6 of 6 and 1 of 6 fixtures do not
   depend on it.
4. **5-claim threshold boundary** (at 4 claims, at 5 claims). Not asserted; the Yes and No examples do not reach it.
5. **units-ceiling twin.** AUD-1 says every seeded pattern has a twin; no twin is defined for units-ceiling. Its fire at
   three EDT-3 denials is asserted only through AUD-2's Yes example. Its no-fire case is not asserted.
6. **Placement of provider-level findings.** The law does not say which claim record carries a finding. Tests match on
   `evidence`, not on placement.
7. **Evidence set for bypass-saturation.** Not defined (all XS claims, all column-two claims, or the claims that count
   toward the threshold). AUD-2 asserts only that evidence is non-empty, sorted, and a subset of the provider's claims.
8. **Console-script name.** `claims-audit` comes from ARCHITECTURE.md §4. `parts/audit/pyproject.toml` has no
   `[project.scripts]` yet. The green cell adds it. The tests locate the script in the interpreter's bin directory.
9. **CLI smoke slice.** The slice is `contracts/examples/adjudicated-claim.01.json` and `.02.json`.
   `data/expected/adjudicated.jsonl` is produced in wave 3 and does not exist yet.
10. **AUD-2 No example** (`{"rule":"units-ceiling","score":0.91}`) is checked against `audited-claim.schema.json`, which the
    contract already defines. That part of the test is contract-only; the test is red because of the missing CLI.

## Post-rulings (spec/WAVE2-RULINGS.md, commit a25a69b)

Revision: `a25a69b` (rulings final; HEAD is now `fbf2b7c`, a WIP snapshot by another lane, and these files are uncommitted against it). The ASK list above is superseded by R-25 to R-34 and R-40; the rulings are cited in
the test comments. Uncommitted.

Changes to the tests: `--plan data/plan` on every run (R-1, R-26); column-two lines are column2 membership in any row,
dates ignored (R-25); the second seeded provider 1900000051 with five one-line XS claims, flagged (R-25, R-28); exact
finding and placement on every record, with no other finding anywhere (R-30, R-31); 8 of 10 fires, 7 of 9 does not,
ZZ310 claims added without changing evidence (R-27); 4 of 4 does not fire (R-28); the units-ceiling twins: two claims
and one claim with three denied lines, no finding (R-29); ZZ310 fixture at 7 units on one line (R-40); smoke test with
`--plan`, golden first record, empty second findings (R-33).

Commands and counts (`UV_OFFLINE=1`, `uv run --frozen`):

| Command | Collected | Passed | Failed | Skipped |
|---|---:|---:|---:|---:|
| `pytest parts/audit -q -rA` | 2 | 1 | 1 | 0 |
| `pytest acceptance/test_audit.py -q -rA` | 2 | 0 | 2 | 0 |
| `pytest parts/audit acceptance/test_audit.py -q` | 4 | 1 | 3 | 0 |

`mypy --strict` and `ruff check` / `ruff format --check` clean on both files.

Failure reasons, one per test:
- `acceptance/test_audit.py::test_aud1_seeded_fires_twin_does_not`: `AssertionError: AUD-1: the claims-audit console script does not exist yet (ARCHITECTURE.md §4)`
- `acceptance/test_audit.py::test_aud2_findings_carry_law_and_sorted_evidence`: `AssertionError: AUD-2: the claims-audit console script does not exist yet (ARCHITECTURE.md §4)`
- `parts/audit/tests/test_audit_cli_smoke.py::test_claims_audit_runs_on_fixture_slice_and_exits_zero`: `AssertionError: claims-audit console script does not exist yet (ARCHITECTURE.md §4); ...`

Value assertions, checked against a throwaway echo stub outside the repository (no findings, not committed). Each
fails with the ruling's expected value, so each is reachable:
- Seeded provider, R-31 and R-30: `findings on CLM-2026-000301 are [], expected [{rule bypass-saturation, law EDT-2, evidence: the six seeded IDs sorted}]`.
- Provider 1900000051, R-25: same shape, five IDs.
- Denominator and threshold, R-27: `findings on CLM-2026-000331 are [], expected [...]` (the eight B claims).
- AUD-2 Yes, R-30: `findings on CLM-2026-000188 are [], expected [{rule units-ceiling, law EDT-3, the three IDs}]`.
- Units twins, R-29 (two claims; one claim of three lines): passed against the stub, as correct for a negative case.
  These cases are red now only because the script is missing. Against a stub that flagged them they would fail.

ASK: none raised. No ruling conflicts with a test or with the data.

## Green run

Red revision: `7cca4ff`. Built on HEAD `528d121` plus uncommitted product files (`parts/audit/pyproject.toml` with
`[project.scripts] claims-audit`, `src/claims_audit/rules.py`, `src/claims_audit/cli.py`). Nothing committed.
`git diff 7cca4ff -- acceptance parts/audit/tests tests contracts data spec` is empty.

| Command | Collected | Passed | Failed |
|---|---:|---:|---:|
| `UV_OFFLINE=1 uv run --frozen pytest parts/audit acceptance/test_audit.py -q` | 4 | 4 | 0 |
| `UV_OFFLINE=1 uv run --frozen pytest acceptance -q` | 19 | 19 | 0 |

Static checks on `parts/audit/src`: `mypy --strict` clean (3 files), `ruff check` and `ruff format --check` clean.
Budget (`bun tools/budget.ts`): `parts/audit 141 / 300`; function-length cap (40) not exceeded.

Law to function: AUD-1 `bypass_saturation`, `units_ceiling` (R-25, R-27 to R-29, R-31); AUD-2 / R-30 `findings_for`;
R-1 / R-26 `cli.main`, `_plan_column`. ASK: none; no law conflicts with a test.
