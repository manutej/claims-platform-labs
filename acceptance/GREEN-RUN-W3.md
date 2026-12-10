# GREEN run: Wave 3, cells 3.2, 3.4, 3.7 (goldens, `./lab run`, seams S-2 and S-4, G-2, G-6, P-1 to P-3)

Revision: `939abb6` plus uncommitted changes (nothing committed): `lab`, `spec/DATA.md` (section 10.1), `tools/gen-expected.ts`,
`data/expected/` (six files). No product code, test, contract or fixture changed.
`git diff 939abb6 -- acceptance/*.py parts/*/tests parts/*/src/test tests` is empty.

## What was added

- `./lab run <intake|coding|edits|adjudication|audit> [flags]`: flags go to the stage. Python stages run through
  `uv run --frozen claims-<stage>`; Java stages run `java -cp` over `parts/*/target/classes`, `libs/contract-java/target/classes`
  and `libs/contract-java/target/xlang.cp`, after an offline `./mvnw -o -q compile` (build output to stderr).
- `./lab run pipeline`: the five stages over `data/fixtures/claims.jsonl` into `out/` (git-ignored): `claim`, `coded`, `edited`,
  `adjudicated`, `audited`, and `rejects.jsonl`. About 3 seconds.
- `./lab test` has a new step `uv run --frozen pytest -q acceptance`, after the Java `verify` step (W3-5 item 2).
- `tools/gen-expected.ts` writes the goldens. Regenerate: `./lab run pipeline && bun tools/gen-expected.ts`.
  Check: add `--check`. Shapes and the readjudicated input: `spec/DATA.md` section 10.1.

## Commands and results

| Command | Result |
|---|---|
| `./lab run pipeline` from a clean copy (tracked files plus the new ones, `uv sync --frozen` offline first) | exit 0, same bytes as the committed `coded.jsonl` and `adjudicated.jsonl` |
| `rm -rf out; ./lab run pipeline; bun tools/gen-expected.ts`, twice | the six files have identical SHA-256 both times |
| `bun tools/gen-expected.ts --check` | `data/expected matches the pipeline run` |
| `./mvnw -o -B verify` | BUILD SUCCESS (includes S-2 both tests, S-3, G-1, G-4, G-5) |
| `pytest -q acceptance` | 35 passed, 1 failed: `test_p2_control_totals` (ASK 1) |
| same, with the one-line fix of ASK 1 applied to a scratch copy of `test_pipeline.py` (deleted) | `test_pipeline.py` 5 passed (P-1, P-2, P-3 with all four replays, G-2, G-6) |
| `pytest -q libs/contract-py parts/intake parts/coding parts/audit tests/data` | 105 passed, 1 failed: `test_vendored_data_stays_inside_the_size_budget` (ASK 2) |
| `sh tests/lab/test_lab.sh` | passed=16 failed=0 |
| `sh libs/xlang-check/check.sh` | 16 of 16 examples byte-equal |
| `bun tools/budget.ts` | passes, total 1564 / 5000 |
| `mypy --strict acceptance/test_pipeline.py` | clean |

So `./lab test` exits 1 at revision `939abb6` plus these changes, on two tests this cell may not edit.

## Counts

| Stage | In | Out | Refused or denied |
|---|---:|---:|---|
| intake | 236 | 227 | 9 rejected |
| coding | 227 | 215 | 12 rejected |
| edits | 215 | 215 | 13 denied lines |
| adjudication | 215 | 215 | 18 denied lines |
| audit | 215 | 215 | 9 findings on 9 claims (2 distinct findings) |

Goldens: `coded.jsonl` 215 lines, `adjudicated.jsonl` 215, `readjudicated.jsonl` 6, `pipeline.jsonl` 236 (215 audited + 21 rejects).

## Counts against the design targets (DATA.md section 4)

| Count | Target | Observed | Why different |
|---|---:|---:|---|
| Claims in | 236 | 236 | same |
| Intake rejects | 9 | 9 | same (INT-1 3, INT-2 2, INT-3 4) |
| Coding rejects | 12 | 12 | same (COD-2 3, COD-3 4, COD-4 2, COD-5 3) |
| Claims reaching edits, adjudication, audit | 215 | 215 | same |
| Audit findings | 2 | 9 | the target counts distinct findings (one `bypass-saturation` on 6 claims, one `units-ceiling` on 3); AUD-2 writes each finding on every claim in its evidence and P-1's count sums those copies: 6 + 3 = 9 |

Not a product bug: the audit rules fire on exactly the two seeded providers' evidence, and the twins stay clean.

## ASKs (the owner decides; nothing was edited to hide them)

1. **P-2 test bug: `test_p2_control_totals` cannot pass with a correct golden.** `_totals(rows: Iterable)` iterates its
   argument once per key, and `_control_observed` passes it a generator (`_totals(r for r in rows if ...)`), so the
   generator is spent after `billed_cents` and every member's `paid_cents`, `PLAN_cents` and `MEMB_cents` read 0. The golden is
   correct (`control-totals.json` member totals sum to the plan totals, which pass the P-2 identity), so the test fails on the
   member part. Fix, one line in `acceptance/test_pipeline.py` `_control_observed`: `_totals([r for r in rows if r["member_id"] == m])`.
   Shown green with that fix. The alternative, writing zeros into the golden to match the bug, would make the golden false.
2. **Data size cap: `tests/data/test_provenance.py::test_vendored_data_stays_inside_the_size_budget` (13,500,000 bytes).** The goldens
   add 511,891 bytes, so `data/` is 13,644,115 bytes, 144,115 over. `coded.jsonl` (113 KB), `adjudicated.jsonl` (189 KB) and
   `pipeline.jsonl` (198 KB) are required by S-2, S-4 and P-3 as written. Fix: raise the cap, for example to 14,000,000, with a
   DATA.md section 8 note as for the fixtures (13.0 to 13.5 million, 2026-12-09). Data was not trimmed.
3. **Audit findings 9 against 2.** Decision for the owner: leave P-1 counting findings written on claims (golden says 9, as
   the red run observed), or count distinct findings (golden 2, test changes). Review 3.8 picks this up (W3-5 item 7).
4. **`tests/lab/test_lab.sh` not extended** for `run pipeline` and the `acceptance` step: the brief forbids a diff under `tests/`.
   Its 16 assertions still pass; `LAB_DRY_RUN=1 ./lab run pipeline` and `./lab test` print the new commands for a later assertion.
5. **Stale TODO** at the top of `acceptance/test_pipeline.py` says `_run` should call `./lab run pipeline` once it exists. It
   still calls each stage CLI directly; no expected value depends on it. Left for the owner.
6. **Appeal claim 236** (APL-2027-0011) stays EDT-3 denied after its `units_correction`: three `ZZ310` lines total 14 units
   against a limit of 6, and the correction fixes line 1 only. The appeal is dismissed by APL-1 (day 181) anyway. Noted in DATA.md 10.1.
