# RED run: Wave 3, cell 3.7 (G-2 Python half, G-6, P-1, P-2, P-3)

Revision: HEAD `3cba37f` when this record was finalized. Earlier runs were at `7c12020`, `3f7b07f`, `d58ff56`,
`594cc64`, `205dcd9` and `89accca`, as other cells committed. `acceptance/test_pipeline.py` is tracked in `89accca`, a
WIP snapshot by another process, and is unchanged since then except for the amendment in this record. No commit was
made by this cell. No product code, data or spec file was changed. Other cells' files in `acceptance/` were not touched.

## Amendment (ruling W3-5, coordinator message)

- P-3: faketime removed. The forced leg runs the Python stages under the RUNNER shim at 2031-01-01 (the same shim as
  `acceptance/test_global.py`, copied and marked "keep identical"). The Java stages are not clock-forced (G-1's source
  scan, W3-4). Replays: sorted by claim ID, reverse claim ID, sorted by (earliest line DOS, claim ID), and forced 2031.
- G-6: audit findings checked for a refusing law and a rule name only; no reason code.
- `./lab run pipeline` TODO added at the top of `test_pipeline.py`; `_run` is kept until the green cell provides it.

## Commands and counts

| Command | Collected | Passed | Failed | Skipped |
|---|---:|---:|---:|---:|
| `UV_OFFLINE=1 uv run --frozen pytest acceptance/test_pipeline.py -q -rA` (current code) | 5 | 2 | 3 | 0 |
| same command, `PYTHONPATH=<scratch>/plant/A` (cent lost in audit) | 5 | 1 | 4 | 0 |
| same command, `PYTHONPATH=<scratch>/plant/B` (coding drops claim 5) | 5 | 1 | 4 | 0 |
| same command, `PYTHONPATH=<scratch>/plant/C` (COD-4 reason `CODE-099`) | 5 | 1 | 4 | 0 |
| same command, `PYTHONPATH=<scratch>/plant2/E` (audit rule names upper-cased) | 5 | 1 | 4 | 0 |
| `UV_OFFLINE=1 uv run --frozen pytest acceptance/test_pipeline.py::test_g6_conservation_and_law_on_every_refusal` with plant2/E | 1 | 0 | 1 | 0 |
| `UV_OFFLINE=1 uv run --frozen mypy --strict acceptance/test_pipeline.py` | clean | | | |
| `UV_OFFLINE=1 uv run --frozen ruff check acceptance/test_pipeline.py` | clean | | | |

`<scratch>` is `/tmp/claude-0/s/049810690580/scratchpad`. Each plant copies one stage package with one change, loaded
through `PYTHONPATH`, so the repository is untouched. Java is built offline by the helper
(`./mvnw -o -q -pl parts/edits,parts/adjudication -am compile`, then the `xlang.cp` classpath).

Replay legs, checked with the test's own helpers outside pytest (the golden is missing, so the test stops first):

| Plant | Reverse claim-ID replay equals default | Forced 2031 replay equals default |
|---|---|---|
| none (current code) | True | True |
| plant2/W: W3-1 reverted, intake decides in input order | **False** | True |
| plant2/D: coding reads the clock (`date.today()` >= 2031 codes against FY2026) | True | **False** |

Observed stage counts on current code. These are observations for the green cell to compare with, not expected values:

| Stage | In | Out | Refused or denied |
|---|---:|---:|---|
| intake | 236 | 227 | 9 refused (INT-1 3, INT-2 2, INT-3 4) |
| coding | 227 | 215 | 12 refused (COD-2 3, COD-3 4, COD-4 2, COD-5 3) |
| edits | 215 | 215 | 13 denied lines |
| adjudication | 215 | 215 | 18 denied lines |
| audit | 215 | 215 | 9 findings on 9 claims (6 EDT-2 bypass-saturation, 3 EDT-3 units-ceiling) |

Against DATA.md §4 design targets (236, 9, 12, 215, 2 audit findings), every count matches except audit findings
(9 observed, 2 targeted). Per DATA.md §4 this is a data-review finding; it has not been edited away.

## Each test, with its red reason

| Test | Current code | Plant A: cent lost | Plant B: claim 5 dropped | Plant C: reason `CODE-099` | Plant E: rule upper-cased |
|---|---|---|---|---|---|
| `test_p1_conservation` | FAIL: `data/expected/counts.json does not exist yet` | missing file | FAIL: `P-1 coding: 227 in, 214 out, 12 refused; not accounted for: ['CLM-2026-000005']` | missing file | missing file |
| `test_p2_control_totals` | FAIL: `data/expected/control-totals.json does not exist yet` | FAIL: `P-2: billed 2922503 != paid 747417 + PLAN 897280 + MEMB 1277716` (identity, before the golden check) | missing file | missing file | missing file |
| `test_p3_replay_matches_golden` (changed) | FAIL: `data/expected/pipeline.jsonl does not exist yet` | missing file | missing file | missing file | missing file |
| `test_g2_every_line_balances` | PASS (see note) | FAIL: `G-2: 90 line(s) do not balance to the cent` | PASS | PASS | PASS |
| `test_g6_conservation_and_law_on_every_refusal` (changed) | PASS (see note) | PASS | FAIL: the P-1 identity message (coding) | FAIL: `G-6: reject CLM-2026-000006 reason 'CODE-099' is not in reason_codes.csv` | FAIL: `G-6: finding on CLM-2026-000017 lacks a refusing law or a rule name` |

Note on the two passes: G-2 and G-6 are properties of the current pipeline, so on unchanged code they pass. Each is
shown red above on a planted fault. The changed G-6 is red on plant E for its stated reason (the rule name), and the
changed P-3 is red on the missing golden. P-3's reverse and forced legs are shown red on plants W and D through the
replay check above. Through pytest they are not shown red, because the golden check stops P-3 first.

## ASKs (status after ruling W3-5)

1. **Forced clock (P-3). Resolved by W3-5.** No faketime; the Python stages run under RUNNER. Open point: the forced
   leg is checked by the replay check above, not by pytest, until the golden exists.
2. **Pipeline runner. Open for the green cell.** `./lab run pipeline` is still a stub; `_run` calls each stage CLI in
   turn, with a TODO at the top of the file. W3-5 says the green cell adds `./lab run pipeline` and an `acceptance/`
   step in `./lab test`.
3. **Test location for G-2 and G-6. Resolved by W3-5.** Both live in `acceptance/test_pipeline.py`; ONTOLOGY.md now says so.
4. **Reason code on findings. Resolved by W3-5.** Findings carry law and rule only; the test checks that.
5. **Golden shapes. Accepted by W3-5.** `counts.json`: `{"claims_in", "intake", "coding", "edits", "adjudication",
   "audit"}`. `control-totals.json`: `{"plan": {billed_cents, paid_cents, PLAN_cents, MEMB_cents}, "members": {id: same}}`.
   `pipeline.jsonl`: audited claims plus every refusal, one canonical line each, compared as sorted lines.
6. **Replay coverage. Resolved by W3-5.** Reverse claim-ID replay added, which exercises INT-2 order independence
   (plant W). The DOS sort breaks ties by claim ID.
7. **Audit findings: 9 observed against 2 targeted.** Explained in this record; taken up by review 3.8.
8. **Java invocation. Resolved by W3-5.** `./lab run <stage>` runs `java -cp` over the built classes; no fat jar.
9. **Other cells.** G-2's Java half, the S-seam tests and the G-1 and G-5 tests belong to other cells.
