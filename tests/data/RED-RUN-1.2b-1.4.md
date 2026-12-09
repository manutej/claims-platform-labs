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

## Round 2: DATA.md §7 rulings applied

Revision: `12cfeac` (DATA.md §7 at `5ec1969`). Uncommitted. Each changed assertion cites its §7 entry in a comment.
Rulings applied: 7.1 (intake shape now validated against `contracts/claim-input.schema.json`), 7.2 (labels, appeals,
three-file directory, canonical form), 7.3 (EDT-2 with XU on ZZ150/ZZ151; XU clean positive), 7.4 (April pin, digest
test, maintainer-only zip test skipped without the cache; provenance source and output sets extended), 7.5 (shape proxy
only, unchanged), 7.6 (exact counts: 25 and 30 HCPCS/ZZ, 55 codes, 110/90 split, 40 to 60 diagnoses, age lists 42/125/2,543/856
total 3,566, POS 52 rows with 59 and 98 absent), 7.7 (per-unit inclusive band; J0696 and G0438/G0439 pairings), 7.8
(RT/LT exactly 4 across claims; audit providers 6 each with twin and threshold checks; half-cent exactly 6 with network
and deductible rules; QF-STANDARD deductible exactly 2), 7.9 (M722 and M7221 at least 3 each), 7.10 (3-file size).

### Counts

| Command | Collected | Passed | Failed | Skipped |
|---|---:|---:|---:|---:|
| `uv run pytest tests/data/test_invariants_2_3.py -q` | 8 | 0 | 8 | 0 |
| `uv run pytest tests/data/test_provenance.py -q` | 7 | 5 | 2 | 0 |
| `MYPYPATH=data/fetch uv run mypy --strict tests/data/test_invariants_2_3.py` | clean | | | |
| `bun test tools/gen-plan.test.ts` | 14 | 13 | 1 | 0 |
| `bun test tools/gen-fixtures.test.ts` | 38 | 0 | 38 | 0 |

The skip in `test_april_2026_billable_set_equals_october_2025` is reached only after its pin assertions pass. It is
red now, so no skip is counted. In a clean clone the reason is "no download cache; run `python data/fetch/fetch_cms.py fetch`
to enable this check".

### Failure lines (new and changed assertions)

- `test_invariants_2_3.py::test_april_2026_billable_set_equals_october_2025` (§7.4(b)): `DATA.md:84: the April 2026 check file is not pinned in data/SOURCES.json`
- `test_invariants_2_3.py::test_april_2026_recorded_billable_digest_equals_october_2025` (new, §7.4(a)): same line.
- `test_invariants_2_3.py::test_age_edits_has_the_four_lists_with_the_named_codes` (§7.6): `DATA.md:85: data/mce/age_edits.tsv does not exist yet`
- `test_invariants_2_3.py::test_pos_table_lists_the_required_place_of_service_codes` (§7.6): `DATA.md:86: data/pos/pos.tsv does not exist yet`
- `test_invariants_2_3.py::test_new_files_add_under_point_two_megabytes` (§7.10): `DATA.md:88: icd10cm/releases.json does not exist yet`
- `test_invariants_2_3.py::test_releases_json_lists_the_two_releases_in_order` and `test_a_third_release_row_needs_only_data`: `DATA.md:83: data/icd10cm/releases.json does not exist yet`
- `test_invariants_2_3.py::test_every_age_edit_code_exists_in_fy2026_or_fy2027`: `DATA.md:85: data/mce/age_edits.tsv does not exist yet`
- `test_provenance.py::test_sources_json_records_url_date_and_sha256` (§7.4): `assert {…pcs-file.zip} == {…code-sets}`: the April, code-editor and POS sources are not pinned. This test was green in round 1.
- `test_provenance.py::test_output_checksums_match_sources_json` (§7.4): `assert {…fy2027.tsv} == {…its.tsv, …}`: the three §2.3 outputs are not pinned. This test was green in round 1.
- `gen-plan.test.ts`: `exactly 2 QF-STANDARD members have met the 100000 out-of-network deductible (new)`: `expected 2, received 0`.
- `gen-fixtures.test.ts`: all 38 tests stop in the `beforeEach` exit-code guard, `expected 0, received 1`, as in round 1. The new tests are `output directory holds exactly the three files`, `clean claims split 110 and 90`, `every line of a claim has one date of service`, `40 to 60 distinct diagnosis codes`, and `XU on ZZ150 with ZZ151 after 2025-10-01 is clean`. The round-2 row assertions behind the guard are still unverified until the generator exists.

Every red above is an `AssertionError` or a bun `expect` failure. None is a KeyError, TypeError, import or collection error.

### Points §7 does not settle (asserted as written, flagged for the owner)

1. Deductible witness count: §3 line 106 says "at least 2" QF-STANDARD members at 100000. §7.8 says "2 such members", and the round-2 instruction says exactly 2. Asserted as exactly 2 in `tools/gen-plan.test.ts`.
2. Code-editor and place-of-service sources are keyed by URL. §7 names only the April source. The POS page's size is not ruled, so only `bytes > 0` is asserted.
3. `test_licenses_md_quotes_the_captured_pages_verbatim` still checks only the original three URLs. The new sources are not yet in `data/LICENSES.md`; that is the §6 item 5 work.
4. §7.8 says no other provider reaches either AUD-1 threshold. The units-ceiling part is checked as fewer than 3 EDT-3 labelled claims per code per non-audit provider. The EDT-3 row (three ZZ310 claims from one provider) may conflict with this if those three share a provider outside the audit pair. The test will show it when the fixtures exist.
5. Bypass-saturation is checked on every claim billed by each non-audit provider, including edge claims.
6. `test_provenance.py` is now red for the new sources and outputs, as §7.4 intends. It turns green when 1.2b outputs exist and are pinned. The rebuild test still uses the four built outputs, because the three §2.3 files are not fetcher output in the build.

## ASK from green (cell 1.4, `tools/gen-fixtures.ts`, 2026-12-09)

Green revision base: `44891f9`. Nothing committed. The generator writes `data/fixtures/` for `--seed 1`.

1. **INT-1 "leading 3" (DATA.md §4 line 128) against G-3 (`acceptance/test_global.py`).** The only faithful form of the
   case is the one in ONTOLOGY INT-1: a ten-digit NPI starting with 3 whose check digit is otherwise right (the file has
   `3900000024`, billing and rendering). G-3 flags every ten-digit token that does not start with 1 or 2 ("NPI-shaped
   value must start with 1 or 2 and fail the real check digit") in every shipped text file, `data/fixtures/` included.
   So two tests are red and stay red, by design, rather than bend the data:
   - `tools/gen-fixtures.test.ts`: `every identifier in the fixtures passes G-3` (2 findings, both the same value)
   - `acceptance/test_global.py::test_g3_no_shipped_identifier_is_real` (the same value, once `data/fixtures/` exists)
   The INT-1 bun test itself passes (it asks for an NPI with a leading 3, any length). Owner to choose one:
   (a) let G-3 skip the one INT-1 leading-3 value in `data/fixtures/claims.jsonl` (an allowlist of one value that is
   still checked against the real check digit), or (b) change the case to a nine-digit value starting with 3, which
   loses the "check digit otherwise right" half of the case. Not done here: either choice rewrites a spec line or a
   detector, and neither is the generator's to make.
   Also note: ONTOLOGY INT-1's wrong-check example (value withheld: it passes the real check) is the REAL check digit for stem `190000001` (DATA.md §5:
   real 3, fictional 0), so G-3 would flag it. The fixture uses a digit that is neither the fictional nor the real one.
2. **Flag 4 (units-ceiling), resolved without a conflict.** The three EDT-3 `ZZ310` claims are billed by the audit
   provider `1900000028`, not by a provider outside the pair. §7.8 says "no other provider reaches either AUD-1
   threshold", and the red test enforces it for every non-audit provider, so the units-ceiling finding belongs to the
   audit side. Result: `1900000028` trips both rules (bypass-saturation and units-ceiling), the twin `1900000036`
   trips neither, and the target of 2 audit findings holds. If the owner wants the units-ceiling finding on a
   third provider, §7.8 and the red test must say so first.
3. **Appeals (DATA.md §4 line 149).** The twelve rows cover: four overturns (ADJ-1, ADJ-4, EDT-3, ADJ-2 with their
   evidence), two upheld (appealable law, evidence missing), EDT-2 and EDT-1 (not appealable), one appeal of a paid
   line, day 180 and day 181 of APL-1, and the repeat. ONTOLOGY APL-2 says non-appealable and paid lines are
   "dismissed" in the Law line but shows `upheld` for an EDT-2 note in its example; the fixture does not choose, it
   only supplies the inputs. The expected outcomes are the pipeline's to produce.
4. **Size budget (`tests/data/test_provenance.py::test_vendored_data_stays_inside_the_size_budget`, cap 13,000,000).**
   `data/` held 12,949,731 bytes before this cell; the three fixture files add 186,731 (claims 173,617, labels 10,856,
   appeals 2,258), so the total is 13,136,462 and the test is red. The claims are already canonical (sorted keys, no
   spaces) and the FHIR shape is fixed by `claim-input.schema.json`, so the bytes cannot shrink. Owner to raise the
   cap (13,500,000 leaves room) or to say what to cut; not changed here (it is a test).
