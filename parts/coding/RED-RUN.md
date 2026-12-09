# RED run: Wave 2, coding lane (COD-1 to COD-5, COD-3 in two steps, CLI smoke)

Revision: `781cd5e`, with uncommitted red file `acceptance/test_coding.py` (the coding tests live in `acceptance/`, the
location ONTOLOGY.md's Test fields name; `parts/coding/tests/` holds only the skeleton smoke test). No product code under
`parts/coding/src`, no data, no schema was written. Nothing committed. `spec/MUTATIONS.md` was not read.

## Commands and counts

| Command | Collected | Passed | Failed | Skipped |
|---|---:|---:|---:|---:|
| `UV_OFFLINE=1 uv run --frozen pytest acceptance/test_coding.py -q -rA` | 8 | 0 | 8 | 0 |
| `uv run --frozen pytest parts/coding -q` (skeleton only) | 1 | 1 | 0 | 0 |
| `uv run --frozen mypy --strict acceptance/test_coding.py` | clean ("no issues found in 1 source file") | | | |
| `uv run --frozen ruff check acceptance/test_coding.py` | clean ("All checks passed!") | | | |
| `uv run --frozen ruff format acceptance/test_coding.py` | applied once (layout only) | | | |

## One failure line per test

Every failure is an assertion that the product entry point does not exist yet. No test reaches a law value yet, and none
fails on an import or collection error (`_entry()` looks each entry point up by reflection).

- `test_cod1_seventh_character_and_placeholder_preserved`: `AssertionError: claims_coding.normalize does not exist yet`
- `test_cod2_header_codes_are_not_billable`: `AssertionError: claims_coding.codeset does not exist yet`
- `test_cod3_single_release_form` (step 2.3): `AssertionError: claims_coding.codeset does not exist yet`
- `test_cod3_validity_follows_date_of_service` (step 2.4): `AssertionError: claims_coding.registry does not exist yet`
- `test_cod3_result_is_independent_of_claim_order` (step 2.4): `AssertionError: claims_coding.registry does not exist yet`
- `test_cod4_principal_and_duplicates`: `AssertionError: claims_coding.sequencing does not exist yet`
- `test_cod5_age_boundaries_and_leap_day`: `AssertionError: claims_coding.age does not exist yet`
- `test_cli_smoke_runs_on_fixture_slice`: `AssertionError: claims-coding console script is not installed (parts/coding has no CLI yet)`

## COD-3 in two steps

- Step 2.3 (single-release form) is `test_cod3_single_release_form`. It needs only `claims_coding.codeset.is_billable`
  and one release table at a time. Green there, on its own, means the single-release form is done.
- Step 2.4 (registry and cache key) is the two ONTOLOGY tests. They need `load_registry`, `release_for` and
  `check_diagnosis`. They stay red after 2.3. `test_cod3_validity_follows_date_of_service` also carries the third-row
  releases.json case that DATA.md ruling 7.5 assigns to this lane.
- No pytest marker was used. Separate function names keep the two steps apart, so no `cod3_full` marker or new
  pytest marker registration is needed.

## ASK (nothing asserted on the disputed reading)

1. **Entry-point names.** The spec names none. The tests assume: `claims_coding.normalize.normalize(raw)`;
   `claims_coding.codeset.is_billable(code, table_path)`; `claims_coding.registry.load_registry(reference_dir)` returning
   an object with `release_for(dos)` whose result has `.id`; `claims_coding.validate.check_diagnosis(code, dos, registry)`;
   `claims_coding.sequencing.sequence_law(codes)`; `claims_coding.age.age_on(dob, dos)` and
   `claims_coding.age.age_law(code, dob, dos, edits_path)`; and a console script `claims-coding`. Each check returns the
   refusing law ID or `None`. Green must provide these, or the owner renames them here and in the tests.
2. **Which law ID refuses a release-driven header or absence.** `M722` on 2026-10-01 and `M7221` on 2026-09-30 (and
   `I420` on 2026-11-15, `I4201` on 2026-08-20 from DATA.md:132). COD-3's No example says "rejected" without an ID.
   COD-2 says a flag-0 code is refused by COD-2, and a code not in the release is refused by COD-2 too. DATA.md §4 lists
   these four under COD-3. The test asserts refusal (`is not None`) and asserts neither ID. Owner to choose one ID or
   state both.
3. **New test name.** ONTOLOGY's COD-3 Test field names only the two registry tests. The single-release test,
   `test_cod3_single_release_form`, is a new name and must be added to the Test field in ONTOLOGY.md, or the owner must
   rule otherwise.
4. **CLI smoke slice.** ARCHITECTURE §4 sends intake output into coding. Intake output is not committed, and
   `data/fixtures/claims.jsonl` is intake input. The slice is therefore `contracts/examples/claim.01.json` and
   `claim.02.json` (the golden `claim` records). The owner should confirm, or name a committed intake-output slice.
5. **Not an ASK, recorded for the verifier.** `QA00101` (letter in position 2, 7 characters) is accepted by COD-1
   (3 to 7 characters, one dot removed) and by COD-2 (flag 1). No law excludes it, so it is asserted (fy2026.tsv:27635,
   fy2027.tsv:27750). This closes the gap noted in `data/VERIFIED.md`.

## Other red-state observations (not this lane)

- `acceptance/test_global.py::test_g3_no_shipped_identifier_is_real` is red at this revision, from another lane's
  untracked file: `acceptance/test_intake.py` contains `(the spec's INT-1 No example, withheld: it passes the real check)`, which the scan flags as a real-check-passing value
  starting with 1. This lane did not touch that file. The main session should check it before the wave closes.

## Post-rulings

Applied: `spec/WAVE2-RULINGS.md` at a25a69b (R-2 to R-6, R-35, R-36, R-39; the index row for coding). Change tests
only, no product code, nothing committed.

Changes to `acceptance/test_coding.py`, with the ruling that sets each:

- Entry points (R-2): `registry.load_registry` becomes `codeset.load_registry`; `validate.check_diagnosis` becomes
  `validate.validate_dx`; `release_for` returns `Release | None`.
- COD-3 refusal IDs (R-3): the four `is not None` checks become `== "COD-3"`. Added `S72001` on 2026-10-01 and `A00` on
  2026-09-30 as `== "COD-2"`; `release_for("2025-09-30") is None`; `validate_dx("E119", "2025-09-30") == "COD-3"`
  (`fy2026.tsv:4294`).
- Third release row (R-36): `icd10cm-fy2028`, effective 2027-10-01, file `fy2028.tsv`; asserts `2027-10-01` gives
  `icd10cm-fy2028` and `2027-09-30` gives `icd10cm-fy2027`. This replaces the 2027-04-01 row of DATA.md §7.5.
- Order test (R-3): compares the full result (`None` or the law ID) for each claim, forward, reverse and cold.
- CLI smoke (R-5, R-35, R-39): stdout must equal `coded-claim.01.json` then `coded-claim.02.json` exactly; the rejects
  file must be absent or empty.
- ASK 1 to 4 above are closed by R-2 to R-5. ASK 5 (QA00101) is confirmed by R-6.

Run: `UV_OFFLINE=1 uv run --frozen pytest acceptance/test_coding.py -q -rA` at revision `a25a69b`.
Counts: collected 8, failed 8, passed 0, skipped 0. `mypy --strict` and `ruff check` clean.

Reason each test is red (every one an assertion on a missing entry point, none an import or collection error):

- `test_cod1_seventh_character_and_placeholder_preserved`: `claims_coding.normalize does not exist yet`.
- `test_cod2_header_codes_are_not_billable`: `claims_coding.codeset does not exist yet`.
- `test_cod3_single_release_form` (step 2.3): `claims_coding.codeset does not exist yet`.
- `test_cod3_validity_follows_date_of_service` (step 2.4): `claims_coding.codeset does not exist yet`. Once `codeset`
  exists with `is_billable`, it reports `claims_coding.codeset.load_registry does not exist yet`.
- `test_cod3_result_is_independent_of_claim_order` (step 2.4): `claims_coding.codeset does not exist yet`. Same
  sequence as above.
- `test_cod4_principal_and_duplicates`: `claims_coding.sequencing does not exist yet`.
- `test_cod5_age_boundaries_and_leap_day`: `claims_coding.age does not exist yet`.
- `test_cli_smoke_runs_on_fixture_slice`: `claims-coding console script is not installed (parts/coding has no CLI yet)`.

## Green run, phase A (cells 2.1 COD-1, 2.2 COD-2, 2.3 COD-3 single-release form)

Command: `UV_OFFLINE=1 uv run --frozen pytest acceptance/test_coding.py parts/coding -q -rA`, on top of revision
`fbf2b7c` (red revision 052ad15), with uncommitted product files `parts/coding/src/claims_coding/normalize.py` and
`codeset.py`. Counts: 9 collected (8 acceptance plus the skeleton smoke test), 4 passed, 5 failed.

Pass: `test_cod1_seventh_character_and_placeholder_preserved`, `test_cod2_header_codes_are_not_billable`,
`test_cod3_single_release_form`, and the skeleton smoke test.

Still red, all expected:
- `test_cod3_validity_follows_date_of_service` and `test_cod3_result_is_independent_of_claim_order`: need
  `codeset.load_registry`, `release_for` and `validate.validate_dx` (cell 2.4, the registry). Phase A has no registry.
- `test_cod4_principal_and_duplicates` (cell 2.5), `test_cod5_age_boundaries_and_leap_day` (cell 2.6): not in this phase.
- `test_cli_smoke_runs_on_fixture_slice`: no `claims-coding` console script (the CLI needs `validate_dx`, COD-4 and COD-5).

Phase A code knows one table at a time: `is_billable(code, table_path)` reads that table (cached by path). No date, no
release IDs, no registry. `mypy --strict` and `ruff check` / `ruff format --check` are clean on `parts/coding`.
Budget (`bun tools/budget.ts`): parts/coding 35 / 650 lines (total moves with other lanes).
No ASK: no law and test conflict arose.

## Green run, phase B (cells 2.4 full COD-3, 2.5 COD-4, 2.6 COD-5, CLI)

Command: `UV_OFFLINE=1 uv run --frozen pytest acceptance/test_coding.py parts/coding -q -rA`, on top of 528d121.
Counts: 9 collected, 9 passed, 0 failed. `mypy --strict` and `ruff check` are clean on `parts/coding`.

The F1 reference solution is the change to the phase A code: `codeset.py` gains `Release`, `CodeSetRegistry`
(`release_for`) and `load_registry` (34 lines added, 1 changed), and the new `validate.py` holds `validate_dx`
(COD-3 when billable in another release, COD-2 when billable in none, R-3). `is_billable` is unchanged: its cache is
keyed by the release's table path, so the cache key is already (code, release). New: `sequencing.py` (COD-4), `age.py`
(COD-5), `cli.py` and the `claims-coding` entry in `pyproject.toml`.

Size of the phase B diff in `parts/coding/src` against 528d121: 35 lines in `codeset.py` (34 added, 1 removed) and
195 lines in 4 new files, 230 lines in all (plus 3 in `pyproject.toml`).
Budget: parts/coding 222 / 650 lines. No ASK.

## Verifier follow-up

Command: `UV_OFFLINE=1 uv run --frozen pytest acceptance/test_coding.py -q -rA`. Revision `ddaf0f0` (HEAD moved to
`20cb020`, a WIP snapshot by another thread that carries the same test file; nothing committed here). Product code was
not changed; each plant below was applied to `parts/coding/src/claims_coding` and reverted with `git checkout`
(`git diff` on that path is empty afterwards).

Counts at HEAD: collected 12, passed 11, failed 1, skipped 0. `mypy --strict` and `ruff check` clean.

New or changed tests, each with its red:

- `test_cod3_release_follows_line_dos_not_received_date` (fault 1, F5: release from `received_date`): plant red,
  `AssertionError: refused with COD-3, expected accepted`. Green at HEAD. Law: ONTOLOGY COD preamble ("a claim's date
  of service for coding is its earliest line DOS"), G-1, WAVE2-RULINGS R-35.
- `test_cod4_principal_is_first_listed_by_seq_not_input_order` (fault 2, F9: no sort by seq): plant red,
  `AssertionError: refused with COD-4, expected accepted`. Green at HEAD.
- `test_cod2_pre_release_codes_are_refused_by_the_billable_rule` (fault 3, pre-release code refused COD-2): plant red,
  `AssertionError: assert 'COD-2' == 'COD-3'` on the E119 line. Green at HEAD. The S72001 line only asserts refusal (ASK 6).
- `test_malformed_code_is_refused_and_later_claims_are_still_coded` (fault 4, an 8-character code): red at HEAD,
  `AssertionError: run exited 1 instead of carrying on`. `normalize` raises `ValueError`, `run` returns 1 and no later
  claim is coded. Expected: exit 0, the valid claim on stdout, one reject for the malformed claim.
- Stale comment (item 5): the header now says the two ONTOLOGY COD-3 tests test the registry and the cache key; it no
  longer says they stay red until step 2.4.

ASK 6 (pre-release S72001): WAVE2-RULINGS R-3 says "S72001 ... COD-2 on any date", and its final sentence says a DOS
before the first release returns COD-3. ONTOLOGY COD-3 Law says the same. The two readings conflict for a code that is
billable in no release, so the test asserts refusal only. The owner should choose COD-2 or COD-3.

ASK 7 (malformed code): COD-1 says the result is 3 to 7 characters but does not say what happens to a longer code. COD-2
("valid only if the release table has it") and G-6 (every refusal carries a law and reason; records in = out + rejects)
point to a reject with a law. The test asserts a reject carrying a law and a reason, not which law. The owner should
name the law ID, and whether `normalize` raises or returns the 8-character text for COD-2 to refuse.

## Green run, verifier follow-up

Command: `UV_OFFLINE=1 uv run --frozen pytest acceptance/test_coding.py parts/coding -q`, red revision 72555de. Counts: 13
passed, 0 failed (before the change: 11 passed, 1 failed in `acceptance/test_coding.py`). `mypy --strict` and
`ruff check` clean. Budget: parts/coding 217 / 650.

Changes (product code only):
- `validate.py`: with no release in force, `validate_dx` returns `COD-3` for every code (ONTOLOGY COD-3, orchestrator
  note (a)). 3 lines added, 1 reworded.
- `normalize.py`: no longer raises on a code outside 3 to 7 characters. An 8-character code is billable in no release,
  so it is refused with `COD-2` / `CODE-010` and the run carries on (note (b)). Net 8 lines removed.

Already correct, no change: `code_claim` uses the earliest line DOS (R-35), and COD-4 takes the principal by `seq`
(codes are sorted by `seq` first). Net effect on the phase-B diff: 3 lines added, 8 removed.
`git diff 72555de` on the protected paths shows only `acceptance/test_audit.py`, from the audit lane, not this change.
