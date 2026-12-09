# RED run: Wave 3, cells 3.5 (G-1, G-5) and 3.6 (G-4)

Revision: `d58ff56` (the revision the runs and plants were made on). The brief named `7c12020`, an ancestor of
`d58ff56`; the intake commits between them are another cell's. While this cell was working, another cell's WIP
snapshot `f6dad78` committed the new test files (`acceptance/test_global.py`, the three Java tests). This cell did not
commit. Nothing product-side was changed. HEAD now reads `594cc64`.

## Files written

| Law | Python (`acceptance/test_global.py`) | Java (`parts/adjudication/src/test/java/lab/claims/adjudication/`) |
|---|---|---|
| G-1 | `test_g1_output_is_independent_of_run_date` | `G1NoWallClockTest.java` (`fixedClockDoesNotChangeOutput`) |
| G-4 | `test_g4_canary_values_never_reach_logs` | `G4LogCanaryTest.java` (`canaryAbsentFromLogs`) |
| G-5 | `test_g5_two_runs_are_byte_identical` | `G5TwoRunTest.java` (`twoRunsAreByteIdenticalInInputOrder`) |

The Python tests are at the paths and names ONTOLOGY gives. G-5's Test field names only Python, so the Java two-run
test is a new file in the adjudication part (see ASK 3). No other cell's file was touched.

## Commands and counts

| Command | Collected | Passed | Failed |
|---|---:|---:|---:|
| `.venv/bin/python -m pytest acceptance/test_global.py -q -k "g1 or g4 or g5"` | 6 | 3 | 0 (3 deselected G-3) |
| `.venv/bin/python -m pytest acceptance/test_global.py -q` | 6 | 6 | 0 |
| `./mvnw -o -B -pl parts/adjudication -am test -Dtest='G1NoWallClockTest,G4LogCanaryTest,G5TwoRunTest'` | 3 | 3 | 0 |
| `.venv/bin/mypy --strict acceptance/test_global.py` | clean | | |
| `.venv/bin/ruff check acceptance/test_global.py` | 1 finding | | line 207, `FLY002` in the G-3 self-test, not in this cell's code |

Every test is green on the unplanted code, as expected for a law the product already obeys. Each is then seen red
below, on a plant in a scratch copy of the repository (`/tmp/claude-0/s/049810690580/scratchpad/plant`). The plants
were not made in the shared tree, so other cells' runs were not disturbed. The copy's pristine files were restored
after each plant and checked with `cmp`. The Python plants ran with `PYTHONPATH` pointing at the copy's sources, which
takes precedence over the editable install.

## Plants and red reasons

| # | Law | Plant (scratch copy) | Test | Red reason (the first failing assertion) |
|---|---|---|---|---|
| P1 | G-1 py | `parts/coding/src/claims_coding/cli.py`: the line DOS replaced by `date.today()` | `test_g1` | coding output changes with run date (2026-12-09 against 1999-01-01): the clock decides the release |
| P2 | G-5 py | `parts/coding/src/claims_coding/cli.py`: the input loop iterates `list(set(lines))` | `test_g5` | coding output and coding rejects differ between PYTHONHASHSEED 1 and 2: a hash-set order reaches the output |
| P3 | G-4 py | `parts/intake/src/claims_intake/cli.py`: the reject log line also prints `member=` the member ID | `test_g4` | stderr is `WARN intake reject claim_id=CLM-2026-000001 law=INT-1 member=ZZM000000027`, not the three-field form |
| P4 | G-1 java | `TimelyFiling.java`: `LocalDate.parse(receivedDate)` replaced by `LocalDate.now()` | `G1NoWallClockTest` | source scan: `TimelyFiling.java:19` reads the system clock |
| P4b | G-1 java | same, but the clock read is a method reference (`LocalDate::now`), which the source scan does not match | `G1NoWallClockTest` | behaviour: received 2026-09-01 for DOS 2025-10-01 is judged late (ADJ-1, PLAN-129), when the law says timely (last timely day 2026-10-01) |
| P5 | G-4 java | `AdjudicationCli.java`: the refusal message appends the input line's text | `G4LogCanaryTest` | `claim content ZZM000000010 reached the adjudication log` |
| P6 | G-5 java | `AdjudicationCli.java`: claim lines iterated as `new HashSet<>(claim.lines())` | `G5TwoRunTest` | record 2 adjudication lines are `[2, 1]`, not input order `[1, 2]`. The two-run byte check passed on this plant: record hashes are deterministic across JVMs, so the order assertion is the one that catches it |

Each plant was reverted and the revert confirmed before the next plant. The unplanted copy is green on all three
Python tests and all three Java tests.

## Notes on the tests

- **G-1 Python** runs intake, then coding, in a child interpreter for each run date (1999-01-01, 2026-12-09,
  2031-01-01). A small `RUNNER` replaces the interpreter's date and time when `LAB_FORCED_DATE` is set, then calls the
  stage's own `main(argv)`. The law's expected value is data: `CLM-2026-000001` (`data/fixtures/claims.jsonl:1`, DOS
  2025-10-07, M722) is accepted with release `icd10cm-fy2026` (`data/icd10cm/releases.json`: FY2026 effective
  2025-10-01; `data/icd10cm/fy2026.tsv:19245`: M722 billable 1). The ONTOLOGY Yes example (M722 on DOS 2026-09-30)
  is not in the fixtures, so this witness stands in for it.
- **G-4 Python** uses the first fixture claim with its billing NPI changed to a value that starts with 3, so INT-1
  refuses it. Expected stderr is exactly the G-4 Yes line. Canaries: member ID, DOB, diagnosis codes, the procedure
  code, the rendering NPI. A malformed copy of the same record is also run through intake and coding.
- **G-5 Python** runs the two stages twice with PYTHONHASHSEED 1 and 2, compares SHA-256 of all four outputs, and
  checks the law's order: intake keeps input order, coding keeps intake's order.
- **G-1 Java and the clock.** A JVM cannot have its clock forced in-process. The test has two halves: a source scan of
  the three parts' product sources for clock reads, and a behaviour check on a line whose ADJ-1 answer is fixed by its
  dates. The behaviour half is red on P4b only because today's date (2026-12-09) is after 2026-10-01. On a run date
  before 2026-10-01 it would pass, so this half is not a forced-clock test (ASK 1).
- **G-4 Java** covers `AdjudicationCli` only. `EditsCli` is in another module and is not covered (ASK 4).

## ASKs

1. **Java forced clock.** A real forced clock for the JVM needs `faketime` (not in the offline `./lab test`) or a
   `Clock` seam in product code (a product change). Owner to choose. Until then `fixedClockDoesNotChangeOutput`
   is a source scan plus a date-anchored behaviour check.
2. **Python forced clock.** Uses the `RUNNER` shim, not `freezegun` (not in `uv.lock`). Owner to confirm.
3. **G-5 Java name.** ONTOLOGY G-5 names only the Python test. The Java two-run test is named
   `G5TwoRunTest.twoRunsAreByteIdenticalInInputOrder` in the adjudication part; ONTOLOGY G-5 Test needs the line added.
4. **G-4 Java scope.** Only `AdjudicationCli` is covered. Owner to decide whether `EditsCli` needs a canary test.
5. **Witness claim.** The G-1 Yes example (M722 on DOS 2026-09-30) is not in the fixtures; `CLM-2026-000001` is used.
   Owner to confirm, or add a fixture row.
6. **Commit.** The test files were committed by another cell's WIP snapshot `f6dad78`, not by this cell. Owner to
   decide whether that snapshot stays.
7. **Ruff.** `acceptance/test_global.py:207` (`FLY002`) is in the G-3 self-test written in wave 1. Not changed here.

## Addendum: G-4 canary for EditsCli (ruling W3-4, item 4)

- Test: `parts/edits/src/test/java/lab/claims/edits/G4LogCanaryTest.java`, `canaryAbsentFromLogs`. Same pattern as the
  adjudication test: `coded-claim.01` as line 1, the same record cut off after its member ID as line 2, canaries are
  the member ID, DOB, raw diagnosis and billing NPI. Expected: exit 1, the log names `input line 2`, no canary in the log.
- Command: `./mvnw -o -B -pl parts/edits -am test -Dtest='G4LogCanaryTest' -Dsurefire.failIfNoSpecifiedTests=false`
- Unplanted: 1 run, 0 failures. The plant (P7) was applied in a scratch copy, not the shared tree.
- Plant P7, `parts/edits/src/main/java/lab/claims/edits/EditsCli.java`: a line that contains `ZZM` also prints its
  content to stderr. Red: `G-4: claim content ZZM000000010 reached the edits log`. Reverted and confirmed with `cmp`;
  rerun green (1 run, 0 failures).

## Addendum: G-1 Python source scan (verifier finding)

- Test: `acceptance/test_global.py::test_g1_no_python_product_source_reads_the_clock`. It scans every `*.py` under
  `parts/*/src` and `libs/contract-py/src` for `.today(`, `.now(`, `.utcnow(`, `time.time(`, `time.time_ns(` and
  `time.monotonic(`, module level included. It is the Python half of the W3-4 source scan.
- Command: `.venv/bin/python -m pytest acceptance/test_global.py -k g1_no_python`. Unplanted: 1 passed.
- Plant P8, `parts/coding/src/claims_coding/age.py`, appended at module level: `_BOOT_DAY = date.today()`, which never
  reaches output. Red: `G-1: Python product source reads the system clock: [...age.py:46: _BOOT_DAY = _date.today()...]`.
  Reverted and confirmed with `cmp`. Rerun green.
- Full file after the addition: 7 passed (G-3 x3, G-1, G-4, G-5 and this scan). mypy --strict clean.
- The plant was made in a scratch copy, not the shared tree.
