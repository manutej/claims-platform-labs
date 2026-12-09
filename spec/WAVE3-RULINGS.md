# Wave 3 rulings (orchestrator)

## W3-1 Which duplicate INT-2 keeps (P-3 against INT-2)

- **Conflict**: INT-2 kept "the first claim in input order"; P-3 replays the batch sorted by claim ID and by DOS
  and requires the same records. With two duplicates, the kept claim depends on order, so P-3 cannot hold.
- **Ruling**: INT-2 keeps the claim with the **lowest claim ID** among duplicates; the others are rejected. The
  result no longer depends on input order, so P-3 holds as written ("the same set of records").
- **Reason**: order independence is what G-1 and P-3 ask of every stage; "lowest ID" is one rule a learner can
  check by eye, and it needs no clock or arrival data.
- **Files**: `ONTOLOGY.md` INT-2 Law ("the first claim in input order is the one kept" becomes "the claim with the
  lowest claim ID is kept"). **Tests**: the INT-2 test feeds the duplicates in reverse ID order and asserts the
  lower ID is kept; any golden that changes is regenerated in the same commit as the amendment and the change
  explained.

## W3-2 A failed intake run writes nothing (orchestrator note)

Intake now reads the whole batch before deciding (W3-1), so an input-shape error (R-1, exit 1) stops the run before
any record or reject is written. That is the clearer reading of R-1: a run that exits 1 has no output a later stage
could mistake for a finished batch. The earlier note "nothing is written for that claim" is superseded: nothing is
written for the run.

## W3-3 Seam ASKs (`acceptance/RED-RUN-W3-SEAMS.md`)

1. **S-2 DOS case: add it.** The law's Yes (coded under FY2026, DOS 2026-07-01, edited with pairs active on
   2026-07-01) gets its own Java test, seen red on a plant where edits takes its date from `coding.release_id` or
   the claim instead of the line DOS.
2. **`readjudicated.jsonl`** is the Java adjudicator's output for the corrected claims that appeals re-submits
   (`ARCHITECTURE.md` §4, appeals row), committed so appeals needs no JVM. Its input is the corrected claims built
   from `data/fixtures/appeals.jsonl`. It is generated in cell 3.4 by the same `AdjudicationCli` as
   `adjudicated.jsonl`; S-4's no-loss and denial-classification checks apply to both; the two files are not equal.
3. **S-3 hand-written input: accepted.** The adjudication module depends only on `contract-java`; a cross-module golden
   adds coupling for no gain, and the hand-written values cite their data rows. The whole-pipeline tests (P-1 to
   P-3) cover edits feeding adjudication for real.
4. **Non-empty guard: confirmed.** A golden-reading test also asserts its golden is non-empty and, for S-4, holds at
   least one denial, so it cannot pass on nothing (constitution G3: a check must be able to fail).

## W3-4 Global-law ASKs (`acceptance/RED-RUN-W3-GLOBAL.md`)

1. **Java forced clock**: no `Clock` seam and no `faketime`. G-1 forbids reading the clock at all, so the Java check is
   a source scan of `src/main` for clock reads plus the date-anchored behaviour check. A seam would add a concept
   learners do not need.
2. **Python forced clock**: the `RUNNER` shim is accepted; no new dependency.
3. **G-5 Java name**: added to the G-5 Test field in `ONTOLOGY.md`.
4. **G-4 Java scope**: `EditsCli` also gets a canary test (it writes to stderr too); same pattern, edits module.
5. **Witness claim**: `CLM-2026-000001` stands in for the G-1 Yes example; the M722 boundary itself is covered by
   `acceptance/test_coding.py`. No fixture row added (it would move every golden count).
6. **Commit**: the WIP snapshot that swept the files in stays; this ruling commit is the record.

## W3-5 Pipeline ASKs (`acceptance/RED-RUN-W3-PIPELINE.md`)

1. **Forced clock**: no `faketime` (not installable here, and not needed). P-3's forced-date leg runs the Python stages
   under the `RUNNER` shim at 2031-01-01; the Java stages are covered by G-1's source scan (W3-4). P-3 amended.
2. **Pipeline runner and the done-check**: the green cell adds `./lab run pipeline` (and `./lab run <stage>`), and
   `./lab test` gains an `acceptance/` step. Until now `./lab test` did not run `acceptance/` at all; that gap is
   closed in this wave.
3. **G-2 and G-6 tests** live in `acceptance/test_pipeline.py`; the Test fields in `ONTOLOGY.md` now say so.
4. **Reason code on findings**: G-6 amended. Rejected claims and denied lines carry a reason code; audit findings carry
   law and rule only. No contract change.
5. **Golden shapes**: the three shapes in the red run are accepted as written, and the green cell documents them in
   `DATA.md` §10.
6. **Replay coverage**: P-3 adds a reverse claim-ID replay, so INT-2's order independence (W3-1) is exercised; "sorted
   by DOS" breaks ties by claim ID. P-3 amended.
7. **Audit findings, 9 against a target of 2**: explained in cell 3.7's counts report and taken up by review 3.8.
8. **Java invocation**: `ARCHITECTURE.md` §4 now names `./lab run <stage>`, which runs `java -cp` over the built
   classes. No fat jar.

## W3-6 After wave 3 green (`acceptance/GREEN-RUN-W3.md`)

1. `test_p2` summed a spent generator (test mechanics, no expected value changed); fixed in its own commit and seen
   red after the fix on a planted cent.
2. The data size cap rises to 14,000,000 bytes (`DATA.md` §10.2 item 1), in its own commit.
3. P-1 counts finding placements (9); the `DATA.md` §4 target counts distinct findings (2). Both stand
   (`DATA.md` §10.2 item 2).
