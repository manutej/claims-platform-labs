# RED run: Wave 2, intake lane (INT-1, INT-2, INT-3) and the intake CLI smoke test

Revision: `781cd5e` plus uncommitted red files (`acceptance/test_intake.py`, `parts/intake/tests/test_cli_smoke.py`,
this file). No product code, no data, nothing committed.

## Commands and counts

| Command | Collected | Passed | Failed | Skipped |
|---|---:|---:|---:|---:|
| `UV_OFFLINE=1 uv run --frozen pytest acceptance/test_intake.py -q` | 3 | 0 | 3 | 0 |
| `UV_OFFLINE=1 uv run --frozen pytest parts/intake -q` | 2 | 1 | 1 | 0 |
| `UV_OFFLINE=1 uv run --frozen mypy --strict acceptance/test_intake.py parts/intake/tests/test_cli_smoke.py` | clean | | | |
| `UV_OFFLINE=1 uv run --frozen ruff check acceptance/test_intake.py parts/intake/tests/test_cli_smoke.py` | clean | | | |
| `UV_OFFLINE=1 uv run --frozen pytest acceptance/test_global.py -q` (G-3 scan) | 3 | 2 | 1 | 0 |

The 1 passing test in `parts/intake` is the existing skeleton smoke test (`__version__`). The G-3 failure is not from
this lane: it is `parts/coding/RED-RUN.md` holding a real-valid NPI literal. The scan reports no finding in
`acceptance/test_intake.py` or `parts/intake/tests/test_cli_smoke.py`.

## One failure line per test (all red on the missing console script, not on a law value)

- **INT-1** `acceptance/test_intake.py::test_int1_check_digit_is_enforced`: `AssertionError: claims-intake is not installed in the workspace venv yet (no console script in parts/intake)`
- **INT-2** `acceptance/test_intake.py::test_int2_duplicate_key_includes_modifier_and_provider`: `AssertionError: claims-intake is not installed in the workspace venv yet (no console script in parts/intake)`
- **INT-3** `acceptance/test_intake.py::test_int3_amounts_exact_and_codes_from_table`: `AssertionError: claims-intake is not installed in the workspace venv yet (no console script in parts/intake)`
- **CLI smoke** `parts/intake/tests/test_cli_smoke.py::test_cli_runs_on_fixture_slice_and_exits_zero`: `AssertionError: claims-intake is not installed in the workspace venv yet (no console script in parts/intake)`

Red-for-the-right-reason caveat: the test inputs are validated against `contracts/claim-input.schema.json` before the
CLI check, so a malformed input would fail on its own message. No test reaches a law value yet, because the entry
point does not exist. Each assertion message names its law.

## Identifiers (DATA.md §8 item 4)

No real-valid NPI is a literal in either file. The INT-1 wrong-digit case uses `1900000020` (fails the fictional and
the real check). The CMS documented value (real-valid, stem 123456789) is computed at test time from stem `123456789` with the real constant 24.
The test helper follows `tools/ids.ts` (stem Luhn sum plus constant). The G-3 scan of the two new files: no findings.

## ASK (owner decisions; each assertion is written so only the law's own reading is asserted)

1. **Entry point.** The spec names the CLI (`claims-intake`, ARCHITECTURE §4) but not its module or function names. The
   tests run it as a black box with `--profile` and `--rejects`. Green must provide the console script with those flags.
2. **Exit code on refusals.** The tests assume a refused claim still exits 0 (refusals go to the rejects file, G-6).
   Owner to confirm.
3. **Fictional table dates.** `procedures_fictional.csv` uses `effective_date` and `termination_date`, where INT-3 says
   `added` and `terminated`. The tests use only DOS inside the window, so they do not read the reading; no boundary
   test on a ZZ code (ZZ900 is the only terminated one).
4. **Derived cases.** Some assertions follow from the law's statement with no Yes or No example: rendering NPI in the
   duplicate key (INT-2), "every line matches" (INT-2), amount "185.5" to 18550 (INT-3, "exactly"), the C5271 boundaries
   on 2025-12-31 and 2013-12-31 (INT-3), and the cross-profile refusals (INT-1: production profile refuses 1900000010,
   fictional refuses the CMS value). Flagged in comments with "Derived". Owner to confirm.
5. **INT-1 No example replaced.** ONTOLOGY's wrong-digit example is real-valid; the test uses `1900000020` instead,
   which fails both checks. ONTOLOGY text should change, or accept the substitution.
6. **Batch isolation for INT-1.** INT-1 runs one CLI call per case. Batching would trip INT-2, because the duplicate key
   does not include the billing NPI.
7. **Style.** ARCHITECTURE §8 says intake uses flake8 at 120 columns with no formatter. The brief asks for ruff and
   mypy --strict, which the tests pass; line length is kept at 120 or under.

## Post-rulings (spec/WAVE2-RULINGS.md, commit a25a69b)

Revision: `a25a69b` plus uncommitted changes (`acceptance/test_intake.py`, `parts/intake/tests/test_cli_smoke.py`,
this file). Nothing committed.

Command: `UV_OFFLINE=1 uv run --frozen pytest acceptance/test_intake.py parts/intake -q -rfE`

Counts: collected 5, failed 4, passed 1 (the existing skeleton test `test_package_exposes_version`), skipped 0.

Mypy and ruff: `mypy --strict` and `ruff check` on the two red files are clean.
G-3: `acceptance/test_global.py` is green (3 passed) after this change.

Each red test fails on the first assertion, the console script check, which is an assertion and not an import or
collection error:

- `acceptance/test_intake.py::test_int1_check_digit_is_enforced`: `AssertionError: claims-intake is not installed in the workspace venv yet`. Red because the entry point is missing. The R-10 rendering-NPI case (billing 1900000010, rendering 1900000020, `INT-1` `INTK-001`) is in the test but not yet reached.
- `acceptance/test_intake.py::test_int2_duplicate_key_includes_modifier_and_provider`: same assertion. Red because the entry point is missing. Expected values follow the amended INT-2 law (first claim in input order is kept; billing NPI not in the key).
- `acceptance/test_intake.py::test_int3_amounts_exact_and_codes_from_table`: same assertion. Red because the entry point is missing. The R-9 ZZ900 boundaries (2026-09-30 accepted; 2026-10-01 and 2023-12-31 refused with `INT-3` `INTK-003`) and the R-37 check `lines[0]["dx"] == [1]` for claim 151 are in the test but not yet reached.
- `parts/intake/tests/test_cli_smoke.py::test_cli_runs_on_fixture_slice_and_exits_zero`: same assertion. Red because the entry point is missing. The R-39 oracle (227 records on stdout, 9 in the rejects file, 236 together) is written but not yet reached.

Ruling changes applied:
- R-1 and R-7: every CLI call passes `--reference data`.
- R-9: ZZ900 boundary claims added.
- R-10: rendering-NPI refusal case added.
- R-11: INT-1 wrong-digit example is `1900000020`, as already used.
- R-37: each accepted record validates against `claim.schema.json` and each reject against `reject.schema.json`; claim 151 asserts `dx == [1]`.
- R-39: smoke test asserts 227 out, 9 rejected, 236 total.
- R-8, R-12 and R-13 need no test change.

Limit: no test reaches a law value yet, because the console script does not exist. The post-rulings tests show the
entry-point gap and nothing about the laws. This is the honest red for this stage.

## Green run

Revision: red `c9756b4`, HEAD `8f262ee`, plus uncommitted intake product code (`parts/intake/src/claims_intake/{cli,parse,npi,dedupe,procedure,log}.py`,
`parts/intake/pyproject.toml` console script). No test, fixture, contract, data or spec file edited by this cell.

Command: `UV_OFFLINE=1 uv run --frozen pytest acceptance/test_intake.py parts/intake -q`

Counts: collected 5, passed 5, failed 0, skipped 0.

- `mypy --strict parts/intake/src` and `ruff check parts/intake/src`: clean.
- G-3 (`acceptance/test_global.py`): 3 passed.
- Budget (`bun tools/budget.ts`): parts/intake 172 / 450 lines.
- `./lab test`: Python 106 collected, 105 passed, 1 failed (`parts/audit/tests/test_audit_cli_smoke.py`, the audit lane's
  expected red); Java edits lane red as expected. No intake or other-lane regression.

Notes: INT-1 checks billing and rendering NPI (R-10). Check order is INT-1, INT-2, INT-3 (R-35). A line whose amount is
not exact decimal text is refused with INT-3 and cannot be a duplicate. R-13 (house style) is not followed: the brief
asked for mypy --strict and ruff clean, so the code is fully typed. R-37 asks this cell to update the `lines[].dx` note in
`contracts/FHIR-MAPPING.md`; not done because the brief forbids editing contracts. Owner to apply.

## Verifier follow-up (fresh verifier at ac51ee7; revision ddaf0f0)

Command: `UV_OFFLINE=1 uv run --frozen pytest acceptance/test_intake.py parts/intake -q -rfE`

Counts on the current code: collected 8, failed 2, passed 6, skipped 0. The 6 passes are the existing five intake
acceptance tests plus the skeleton test. The 2 failures are the new tests below, each red for its stated reason.

Planted fault for finding 1: `procedure.py` changed `start <= dos` to `start < dos`. The new start-boundary test went red
(`CLM-2026-000181` was refused as INT-3 instead of accepted). The plant was reverted with `git checkout`; no product file
is changed.

- **Finding 1, INT-3 start boundary** `test_int3_start_date_is_inclusive`: passes on the current code (correct), red on the plant.
  ZZ120 at DOS 2025-10-01 accepted, DOS 2025-09-30 refused (data/plan/procedures_fictional.csv:10, `effective_date`).
- **Finding 2, amount text with a newline** `test_int3_amount_text_with_trailing_newline_is_not_accepted`: red on the current code: `AssertionError: '185.00' plus a newline was accepted` (billed 18500). ASK: INT-3 says "decimal text" and the input shape says the same, but the law does not say whether such a line is an input-shape error (exit 1, R-1) or an INT-3 refusal. The test accepts either and refuses only the acceptance as 18500. Owner to choose.
- **Finding 3, zero-line claim** `test_zero_line_claim_is_an_input_shape_error_not_a_duplicate`: red on the current code: `AssertionError: R-1: a zero-line claim must exit 1 (input shape), got 0`. The claim-input schema has `item` minItems 1, so the record is not a shape-valid input, and R-1 says that exits 1. No law ID covers a shape error. The test asserts only that the claim is not refused as INT-2 (the `all([])` result) and that the run exits 1. ASK: owner to say whether a shape error should be a G-6 reject with a law, or stay an exit-1 error.

Lint: `mypy --strict` and `ruff check` are clean on `acceptance/test_intake.py`. G-3 (`acceptance/test_global.py`): 3 passed.

## Green run, verifier follow-up

Command: `UV_OFFLINE=1 uv run --frozen pytest acceptance/test_intake.py parts/intake -q`

Counts: collected 8, passed 8, failed 0, skipped 0. `mypy --strict parts/intake/src` and `ruff check parts/intake/src`: clean.
Budget (`bun tools/budget.ts`): parts/intake 177 / 450 lines.

Lines changed (only `parts/intake/src/claims_intake`, +8 -3):
- `parse.py`: `_AMOUNT` loses `^`/`$` and `to_cents` uses `fullmatch`; new `_SHAPE` (schema `net.value` pattern, `fullmatch`)
  makes `_parse_line` raise `ValueError` for text like "185.00\n"; `parse_claim` raises `ValueError` for an empty `item`.
  Both reach the existing handler in `cli.run`: exit 1, stderr names the input line number only, nothing written (R-1, G-4).
- `dedupe.py`: `is_duplicate` returns `bool(claim["lines"]) and all(...)`, removing the `all([])` INT-2 cause.

Test, contract, data and spec files are unchanged by this lane (`git diff HEAD` on them is empty).

## Wave 3: W3-1 (INT-2 keeps the lowest claim ID)

Revision: `7c12020` plus an uncommitted change to `acceptance/test_intake.py` (the INT-2 test only). No product code, no
data, nothing committed. Ruling: `spec/WAVE3-RULINGS.md` W3-1 ("INT-2 keeps the claim with the lowest claim ID among
duplicates; the others are rejected").

Change: the INT-2 test feeds `CLM-2026-000143` before `CLM-2026-000141` (reverse claim-ID order). Expected values for
141 (accepted) and 143 (refused with INT-2) carry a W3-1 comment. Nothing else in the test changed.

### Commands and counts

| Command | Collected | Passed | Failed | Skipped |
|---|---:|---:|---:|---:|
| `UV_OFFLINE=1 uv run --frozen pytest acceptance/test_intake.py parts/intake -q -rfE` | 8 | 7 | 1 | 0 |
| `UV_OFFLINE=1 uv run --frozen pytest acceptance/test_global.py -q` (G-3) | 3 | 3 | 0 | 0 |
| `UV_OFFLINE=1 uv run --frozen ruff check acceptance/test_intake.py` | clean | | | |

### Red reason

`acceptance/test_intake.py::test_int2_duplicate_key_includes_modifier_and_provider` fails at line 236, on
`_assert_accepted(run, "CLM-2026-000141")`: `CLM-2026-000141 was not accepted; rejected {'law': 'INT-2', 'reason':
'INTK-002', ...}`. The current code (`parts/intake/src/claims_intake/dedupe.py`, `cli.py`) keeps the first claim in
input order, so `CLM-2026-000143` is accepted and the lower ID is refused. This is an assertion failure on the W3-1
rule, not an import or collection error. The other INT-1 and INT-3 tests in the file, and the CLI smoke test, pass.

### Golden and fixture check (read only, not changed)

Method: ran `.venv/bin/claims-intake --profile fictional --reference data` on `data/fixtures/claims.jsonl` (ascending
ID order) and on the same file reversed. Both runs: 227 accepted, 9 rejected. The duplicate pairs are `CLM-2026-000037`
and `000039`, and `CLM-2026-000051` and `000055`; both pairs match on member, rendering NPI and every line field.

- `data/fixtures/labels.jsonl:39` (`CLM-2026-000039`, `INT-2`): value unchanged under W3-1 (the higher ID is rejected).
  It depends on input order today: the reversed run rejects `000037` instead.
- `data/fixtures/labels.jsonl:55` (`CLM-2026-000055`, `INT-2`): value unchanged under W3-1. Same order dependence: the
  reversed run rejects `000051` instead.
- `parts/intake/tests/test_cli_smoke.py:31-36` (227 out, 9 rejects, 236 in): unchanged under W3-1. The counts do not
  depend on which duplicate is kept.
- `contracts/examples/reject.01.json` and `reject.02.json`: no INT-2 record. Unchanged.
- `data/expected/`: does not exist in this revision. Nothing to check.
- `data/plan/reason_codes.csv:4` and its generator `tools/gen-plan.ts:103`: the text "Duplicate of an earlier claim"
  depends on input order and is no longer accurate under W3-1. A wording change is needed, and the owner should decide
  it. Value unchanged (`INTK-002`).
- Not checked: `tools/fixtures-gen/edge-intake.ts:17-21` and `tools/gen-fixtures.test.ts:524`. They build the INT-2
  copies; I did not confirm which ID the copy gets.

Wave 3: W3-1 green. `cli.run` now parses the whole batch, decides in (claim ID, input index) order so the lowest ID of a
duplicate set is kept, then writes accepted claims and rejects in input order (G-5). Only `parts/intake/src/claims_intake/cli.py`
changed. `pytest acceptance/test_intake.py acceptance/test_global.py parts/intake -q`: 11 passed; mypy --strict and ruff clean;
budget parts/intake 185 / 450. A bad input line now exits 1 before anything is written for the run.
