# RED run: Wave 3, cell 3.7 (G-2 Python half, G-6, P-1, P-2, P-3)

Revision: HEAD `89accca` when this record was finalized. HEAD moved during the run as other work committed (it was
`7c12020` at the first check, then `3f7b07f`, `d58ff56` (intake keeps the lowest claim ID, W3-1 green), `594cc64`,
`205dcd9`). Commit `89accca` is a WIP snapshot by another process; it contains `acceptance/test_pipeline.py` exactly
as written here. No commit was made by this cell. No product code, data or spec file was changed. Other cells' files
in `acceptance/` (`test_global.py`, `test_seams.py`) were not touched.

## Commands and counts

| Command | Collected | Passed | Failed | Skipped |
|---|---:|---:|---:|---:|
| `UV_OFFLINE=1 uv run --frozen pytest acceptance/test_pipeline.py -q -rA` (current code) | 5 | 2 | 3 | 0 |
| same command, `PYTHONPATH=<scratch>/plant/A` (cent lost in audit) | 5 | 1 | 4 | 0 |
| same command, `PYTHONPATH=<scratch>/plant/B` (coding drops claim 5) | 5 | 1 | 4 | 0 |
| same command, `PYTHONPATH=<scratch>/plant/C` (COD-4 reason `CODE-099`) | 5 | 1 | 4 | 0 |
| `UV_OFFLINE=1 uv run --frozen mypy --strict acceptance/test_pipeline.py` | clean | | | |
| `UV_OFFLINE=1 uv run --frozen ruff check acceptance/test_pipeline.py` | clean | | | |

`<scratch>` is `/tmp/claude-0/s/049810690580/scratchpad`. Each plant is a copy of one stage's package with one line
changed, loaded by `PYTHONPATH`, so the repository is untouched. The Java stages are built offline by the helper
(`./mvnw -o -q -pl parts/edits,parts/adjudication -am compile`, then the `xlang.cp` classpath).

Observed stage counts on current code, from one run of the helper. These are observations for the green cell to
compare with, not expected values:

| Stage | In | Out | Refused or denied |
|---|---:|---:|---|
| intake | 236 | 227 | 9 refused (INT-1 3, INT-2 2, INT-3 4) |
| coding | 227 | 215 | 12 refused (COD-2 3, COD-3 4, COD-4 2, COD-5 3) |
| edits | 215 | 215 | 13 denied lines |
| adjudication | 215 | 215 | 18 denied lines |
| audit | 215 | 215 | 9 findings on 9 claims (6 EDT-2 bypass-saturation, 3 EDT-3 units-ceiling) |

Against DATA.md §4 design targets (236, 9, 12, 215, 2 audit findings), every count matches except audit findings:
9 observed against 2 targeted. Per DATA.md §4 this is a finding for the data review; it has not been edited away.

## Each test, with its red reason

Current code (the first column is the only run that matters for "seen red"; the plant columns show the test is not
vacuous).

| Test | Current code | Plant A: cent lost | Plant B: claim 5 dropped | Plant C: reason `CODE-099` |
|---|---|---|---|---|
| `test_p1_conservation` | FAIL: `data/expected/counts.json does not exist yet` | same missing file | FAIL: `P-1 coding: 227 in, 214 out, 12 refused; not accounted for: ['CLM-2026-000005']` | missing file |
| `test_p2_control_totals` | FAIL: `data/expected/control-totals.json does not exist yet` | FAIL: `P-2: billed 2922503 != paid 747417 + PLAN 897280 + MEMB 1277716` (identity, before the golden check) | missing file | missing file |
| `test_p3_replay_matches_golden` | FAIL: `data/expected/pipeline.jsonl does not exist yet` | missing file | missing file | missing file |
| `test_g2_every_line_balances` | PASS (see note) | FAIL: `G-2: 90 line(s) do not balance to the cent` | PASS | PASS |
| `test_g6_conservation_and_law_on_every_refusal` | PASS (see note) | PASS | FAIL: the P-1 identity message (coding) | FAIL: `G-6: reject CLM-2026-000006 reason 'CODE-099' is not in reason_codes.csv` |

Note on the two passes: G-2 and G-6 are properties of the current pipeline, so on unchanged code they pass. Each is
shown red above on a planted fault, which is the proof that it can fail.

Not shown red: the forced-date replay itself. P-3 fails on the missing golden first, and the forced run needs
`faketime`, which is not installed (ASK 1). A planted clock read in coding has therefore not been run.

Replay check on current code, not a golden: the claim-ID-sorted and DOS-sorted inputs each give the same set of 236
records as the default input (215 audited plus 21 refusals). See ASK 6 for what this does and does not exercise.

## ASKs

1. **Forced clock for P-3.** The forced-date replay needs `faketime` on PATH, fixing the clock at 2031-01-01 for every
   stage. It is not installed here. An attempt to install it was refused by the permission system, so it was not
   installed, and the forced run is unverified. The owner must decide: add libfaketime to setup, or choose another
   mechanism. The exact invocation (`faketime -f "@2031-01-01 12:00:00"`) and whether libfaketime fixes the clock the
   JVM reads are both unverified.
2. **No pipeline runner.** `./lab run pipeline` is a stub (`cmd_run` in `lab`: "no parts exist yet"). `_run` in
   `test_pipeline.py` calls the five stage CLIs in turn. Green must provide `./lab run pipeline`; `_run` can then call
   it without changing any expected value. Also: `./lab test` does not run `acceptance/`, so the owner must say where
   P-1 to P-3 run.
3. **Test location for G-2 and G-6.** ONTOLOGY.md names `acceptance/test_global.py` for both. The brief says
   `test_global*.py` belongs to other cells, and `test_global.py` already has another cell's uncommitted change. So
   the two functions are in `acceptance/test_pipeline.py` under the exact names. Owner: amend those two Test fields,
   or move the functions when cell 3.5 or 3.6 has finished.
4. **Reason code on audit findings (G-6).** G-6 requires a reason code on each audit finding.
   `contracts/audited-claim.schema.json` gives findings only `rule`, `law` and `evidence`. The test checks the law
   only. Owner: add a reason field (a contract change) or amend G-6.
5. **Golden shapes are not defined by the spec.** `counts.json`, `control-totals.json` and `pipeline.jsonl` have no
   shape in the spec. The test defines them as follows, and the owner should confirm before green generates them:
   - `counts.json`: `{"claims_in", "intake", "coding", "edits", "adjudication", "audit"}`, with the per-stage counts
     shown in the table above.
   - `control-totals.json`: `{"plan": {billed_cents, paid_cents, PLAN_cents, MEMB_cents}, "members": {id: {the same}}}`.
   - `pipeline.jsonl`: the audited claims and every refusal, one canonical line each. The test compares sorted lines,
     so the file's own order is not tested. Refusals are included on purpose.
6. **Replay coverage (P-3).** The law does not give a tie-break for "sorted by DOS"; the test uses (earliest line DOS,
   claim ID). The claim-ID replay is the identity on the committed fixture, which is already in ID order. The DOS
   replay does not reorder any duplicate pair, since duplicates share a DOS. So P-3 does not currently exercise INT-2
   order dependence. A reversed-ID replay would, but it is not in the law text and has not been added.
7. **Audit findings: 9 observed against 2 targeted** (see the counts section). Data review item.
8. **Java stage invocation.** The part jars (`edits-0.1.0.jar`, `adjudication-0.1.0.jar`) have no `Main-Class`, and
   `ARCHITECTURE.md` §4 names `edits.jar` and `adjudication.jar`. The helper therefore runs `java -cp` over
   `target/classes` and `xlang.cp`. Owner: align §4 with the build, or add a `Main-Class`.
9. **Other cells.** G-2's Java half and the S-seam and G-1 and G-5 tests belong to other cells. Nothing here covers them.
