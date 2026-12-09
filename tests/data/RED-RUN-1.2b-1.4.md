# RED run: Wave 1, cell 1.2b (DATA.md §2.3 invariants) and cell 1.4 (DATA.md §4 fixture tables)

Revision: `0764def`, with uncommitted red files `tests/data/test_invariants_2_3.py` and `tools/gen-fixtures.test.ts`.
HEAD read `10ae750` at the start of this cell and moved to `0764def` during it through commits from other threads
(plates work); neither commit touches these files. No product code, no generator, no data file, no schema was written.
Nothing committed. `spec/MUTATIONS.md` was not read.

## Commands and counts

| Command | Collected | Passed | Failed | Skipped |
|---|---:|---:|---:|---:|
| `uv run pytest tests/data/test_invariants_2_3.py -q` | 7 | 0 | 7 | 0 |
| `MYPYPATH=data/fetch uv run mypy --strict tests/data/test_invariants_2_3.py` | clean ("no issues found in 1 source file") | | | |
| `bun test tools/gen-fixtures.test.ts` | 33 | 0 | 33 | 0 |

`MYPYPATH=data/fetch` is needed because the test imports `fetch_cms`, which lives in `data/fetch/`. The same setting is
needed for `tests/data/test_provenance.py`, which imports it too.

## Failure line per test

Python (`tests/data/test_invariants_2_3.py`), each an `AssertionError` on a file-existence check, with its DATA.md line:

- `test_releases_json_lists_the_two_releases_in_order`: `DATA.md:83: data/icd10cm/releases.json does not exist yet`
- `test_a_third_release_row_needs_only_data`: `DATA.md:83: data/icd10cm/releases.json does not exist yet`
- `test_april_2026_billable_set_equals_october_2025`: `DATA.md:84: the April 2026 check file is not pinned in data/SOURCES.json`
- `test_age_edits_has_the_four_lists_with_the_named_codes`: `DATA.md:85: data/mce/age_edits.tsv does not exist yet`
- `test_every_age_edit_code_exists_in_fy2026_or_fy2027`: `DATA.md:85: data/mce/age_edits.tsv does not exist yet`
- `test_pos_table_lists_the_required_place_of_service_codes`: `DATA.md:86: data/pos/pos.tsv does not exist yet`
- `test_new_files_add_under_point_two_megabytes`: `DATA.md:88: icd10cm/releases.json does not exist yet`

Bun (`tools/gen-fixtures.test.ts`): every test stops in the `beforeEach` guard at line 179 with
`expect(received).toBe(expected)`, `Expected: 0`, `Received: 1`. That is the generator's exit code: `tools/gen-fixtures.ts`
is missing, so bun exits 1. Each test name, all with that same line:

- counts: `claims.jsonl has 236 claims`; `labels.jsonl has exactly one label per claim`; `appeals.jsonl has 12 appeals with one repeated appeal ID`
- clean claims (14): Diagnoses 1 to 4; Diagnoses at least 30 seven-character codes; Diagnoses at least 8 X placeholders; Diagnoses at least 6 single-release codes; Procedures 1 to 3 lines and named HCPCS; Realism 60 to 140 percent; Built-in at least four RT/LT pairs; Built-in exactly 12 audit-provider claims; Built-in exactly 3 anniversary claims; Built-in at least 6 half-cent lines; Built-in POS 10, 02, 22; Built-in deleted pair billed after deletion; Built-in bypass on indicator-1 pair; Built-in unit totals at a limit
- edge cases (13): INT-1; INT-2; INT-3; COD-2; COD-3; COD-4; COD-5; EDT-1; EDT-2; EDT-3; ADJ-1; ADJ-2; ADJ-4
- identifiers (3): two runs with the same seed give identical bytes; every identifier in the fixtures passes G-3; every claim validates against the intake input shape (this one also fails on its own ASK assertion)

The row assertions behind the bun guard have not been run against real output. They become checkable only when the
generator exists, so the green cell must treat them as unverified until then.

## Design choices a reviewer should know

- G-3 over the fixtures reuses `scan_text` and `Scan` from `acceptance/test_global.py`, run by a `uv run python -c`
  one-liner over the generated directory. Spawning `uv run pytest acceptance/test_global.py` was rejected because it
  scans the repository, not the output. No detector logic is reimplemented.
- The fictional NPI check digit comes from `tools/ids.ts` (`fictionalCheckDigit`), not a second copy.
- Clean and edge tests read the vendored plan and ICD tables from `data/`, not the generator's output, so the oracle is
  the spec's tables.

## ASK items (not asserted)

1. **Intake input schema (BUILD-PLAN.md row 1.4 "every input validates against the intake input shape"; ARCHITECTURE.md:47-53).** No intake-input JSON Schema exists in `contracts/`.
   `claim.schema.json` is titled "intake output (CON-1, CON-3)" and requires `claim_id` and `schema_version`, which an
   input lacks. The ASK test fails on purpose until the owner names the schema.
2. **Shape of `claims.jsonl` and `labels.jsonl`.** Assumed: claims use the FHIR-R4 subset of ARCHITECTURE.md:47-53;
   labels are `{"claim_id", "case"}`; appeals carry `appeal_id`; the three files sit at the top of `--out`. Owner to confirm.
3. **EDT-2 `XU` case (DATA.md:136).** It is a pass ("no active pair, so nothing to bypass"), yet it is counted among the
   36 edge cases, which DATA.md:124 defines as "one row per refusal". ONTOLOGY EDT-2 only denies. So the 200 / 36 split
   and the EDT-2 count of 2 are ambiguous. Not asserted: the split, the EDT-2 count, the XU outcome. Asserted: the XS refusal.
4. **April 2026 equality evidence (DATA.md:84).** The file is check-only and its zip is in the git-ignored cache, so a
   clean clone cannot run the comparison. Owner to say whether the result is recorded as a committed digest, or the test
   needs the cache. The test reads the pin from `data/SOURCES.json` and the cached zip named by it.
5. **releases.json third row (DATA.md:83).** "A third row must need no code change" is not testable until a loader
   exists. Only a shape proxy is asserted (keys, date format, order, files present).
6. **"About" counts with no tolerance.** About 25 HCPCS and about 30 ZZ codes (DATA.md:120); about 110 / 90 FY split
   (DATA.md:113); about 60 curated diagnoses (DATA.md:119); about 3,480 age-edit rows (DATA.md:85); about 50 POS rows
   (DATA.md:86). Only named codes and "at least" floors are asserted.
7. **Realism (DATA.md:121).** Per-unit or per-line fee: asserted per unit. "An injection code with an infection
   diagnosis" and "a preventive visit code": no code named, so only `Z0000` on the diagnosis side is asserted.
8. **Built-in positives (DATA.md:122).** An RT/LT pair as two lines on one claim or two claims: asserted as a lower
   bound of 4. Which amount the 3500 bps half-cent applies to, and "at least" or "exactly" 6: lower bound asserted.
9. **M722 "right side of 2026-10-01" (DATA.md:119).** The row says the code is used on the right side, yet gives M722
   before the boundary. Asserted on the two named examples only.
10. **Small conventions, not spec readings.** `age_edits.tsv` code column has no dot (as the ICD tables); "under 0.2 MB"
    read as 200,000 bytes.
