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

## Data review R1 (`spec/DATA-REVIEW-R1.md`, findings F-1 to F-9)

File: `tests/data/test_data_review_r1.py`. Reads committed data only; nothing else edited, nothing committed.
`spec/MUTATIONS.md` was not read.

| Command | Collected | Passed | Failed | Skipped |
|---|---:|---:|---:|---:|
| `uv run pytest tests/data/test_data_review_r1.py -q` | 19 | 0 | 19 | 0 |
| `uv run mypy --strict tests/data/test_data_review_r1.py` | clean ("no issues found in 1 source file") | | | |
| `uv run ruff check tests/data/test_data_review_r1.py` | clean | | | |

Failure line per test, in file order (each an `AssertionError` on a data assertion or a `Path.exists` check):

- `test_f1_example_members_exist_and_keep_one_dob_everywhere` (F-1): `F-1 member mismatch`: `ZZM000000042` is 1961-03-04 in the examples, 2007-12-20 in members.jsonl
- `test_f1_example_claims_match_the_fixture_claim_with_the_same_id` (F-1): `F-1 claim mismatch`: `CLM-2026-000131` and `000188` differ in diagnoses, lines and NPIs from the fixtures
- `test_f1_every_claim_reference_in_examples_and_appeals_resolves` (F-1): `F-1 dangling reference`: `CLM-2026-000245` is cited by `appeal.01.json` and `appeal-decision.01.json`, not in claims.jsonl
- `test_f1_reject_examples_name_the_law_the_fixture_label_gives` (F-1): `reject.01/02` reject `000207` and `000211`, which labels.jsonl calls clean
- `test_f2_scenario_table_exists_with_the_required_header` (F-2): `data/plan/scenarios.csv does not exist yet`
- `test_f2_every_member_carries_a_sex_for_the_scenario_sex_column` (F-2): `40 of 40 members have no F or M sex in members.jsonl`
- `test_f2_every_clean_line_is_allowed_by_one_scenario_row` (F-2): `data/plan/scenarios.csv does not exist yet`
- `test_f2_sex_specific_services_never_share_a_claim_by_scenario_sex` (F-2): `data/plan/scenarios.csv does not exist yet`
- `test_f2_female_and_male_screening_never_share_a_claim_on_today_data` (F-2): `000143` and `000177` carry female and male screening
- `test_f3_members_under_12_carry_no_adult_chronic_diagnosis` (F-3): `000003`, `000005`, `000233` carry E11x, J44x, G89x under 12
- `test_f4_vision_frames_carry_an_eye_diagnosis` (F-4): eight clean V2020 claims have no H00 to H59 diagnosis
- `test_f4_poisoning_and_head_injury_take_no_mobility_or_surgical_supply` (F-4): clean claims with T36 to T65 or S06/S09 carry E0100, E0105, E0114, L1830, A4550 or J2270
- `test_f5_vaccine_administration_is_not_billed_at_telehealth_pos` (F-5): G0008 or G0009 at POS 02 or 10 (for example `000030`)
- `test_f5_screening_and_collection_are_not_billed_at_pos_02` (F-5): G0121, G0102, G0103 or Q0091 at POS 02 (for example `000042`)
- `test_f5_frames_and_dme_are_not_billed_in_hospital_pos` (F-5): V2020 or DME at POS 21 to 23 (for example `000039`)
- `test_f6_no_fee_value_is_shared_by_more_than_three_codes` (F-6): 13 fee values shared by more than three codes (for example 2500 on A4310, G0008, J2270, V2020, ZZ110, ZZ130, ZZ142, ZZ301)
- `test_f7_appeal_dates_run_claim_created_then_filed_then_decided` (F-7): every decision_date precedes filed_date; `APL-2027-0009` is filed before claim `000196` was created
- `test_f8_plantar_fibromatosis_is_not_billed_for_an_infant` (F-8): `000139` carries M722 for member `ZZM000000001`, age 0
- `test_f9_medicare_wellness_codes_only_at_65_and_over` (F-9): six clean claims bill G0438 or G0439 at ages 45 to 62

Notes for the data cell:

1. `members.jsonl` has no sex field. F-2's sex rule has nothing to check until members carry one; the sex test is red for that reason, not for a data row.
2. The F-6 threshold of three: the review counted about ten values; the table holds thirteen on this count (every row, both rate classes, both dates).
3. F-4 eye rule: H00 to H59 only. Ear codes (H60 to H95, e.g. H6690 on `000039`) do not count as an eye diagnosis.
4. The scenario tests need `data/plan/scenarios.csv` first; they fail on existence until it is written, and the direct F-2 and F-3 to F-9 tests fail on the claims themselves.

## GREEN run for data review R1 (cell 1.5 fix): ASK items

17 of the 19 R1 tests are green. Two stay red because going green would bend the test or a law. A third test, outside R1, goes red because it asserts the old shape. No test file was edited (`git diff 81b5548` over `tests/data/*.py`, `tools/*.test.ts`, `acceptance/*.py`, `libs/contract-java/src/test` is empty).

1. **ASK `test_f4_vision_frames_carry_an_eye_diagnosis` (red on purpose).** `EYE_DX = re.compile(r"H[0-5][0-9]")` is applied with `fullmatch` to
   undotted codes, so it matches only three-character codes. Every vision claim now carries a real eye diagnosis (`H5213`, `H5203`,
   `H524`; the scenario table allows nothing else with `V2020`), and the six claims fail only on the pattern. The only billable
   three-character codes in H00 to H59 are `H22`, `H28`, `H32` and `H42`, which are "in diseases classified elsewhere" manifestation
   codes and cannot be listed first. Fix is in the test: `H[0-5][0-9][0-9A-Z]*` (the reviewer's own words were "an eye diagnosis, H00 to H59").
2. **ASK `test_f7_appeal_dates_run_claim_created_then_filed_then_decided` (red on purpose).** It asserts `created <= filed_date <=
   decision_date`. APL-1 (ONTOLOGY.md, `appeal.01.json`) counts the 180 days from the decision date to the filing date, so
   `decision_date <= filed_date` is the law, and the day-180 and day-181 appeals (`filed_date` 2027) can never satisfy
   `filed_date <= decision_date`. The fixtures now follow the law and the reviewer's point: `created <= decision_date <= filed_date`
   for all 12 appeals (a decision falls on 2026-11-10 or the day after the claim arrived, whichever is later). Fix is in the
   test: assert `created <= decision_date <= filed_date`.
3. **ASK `tools/gen-plan.test.ts` "members: ZZM ids, no names ..." (was green, now red).** Two assertions pre-date R1: the key list of
   a member row is the seven old keys, and no key may match `/sex/`. R1's own F-2 test requires `sex` in `members.jsonl`, so both
   cannot hold. Fix is in the test: append `"sex"` to the key list and drop `sex` from the forbidden-key pattern. The other 74
   `tools/` tests pass. `scenarios.csv` is built by `buildScenarios()`, not `buildPlan()`, so the "exactly the eleven files" test stays green.

## Data review R2 (`spec/DATA-REVIEW-R2.md`, findings R2-1 to R2-6 and learner load)

File: `tests/data/test_data_review_r2.py`. Reads committed data only; nothing edited, nothing committed.
`spec/MUTATIONS.md` was not read. Frequency and pairing rules apply to clean claims; no edge case is needed to test a frequency law.

| Command | Collected | Passed | Failed | Skipped |
|---|---:|---:|---:|---:|
| `uv run pytest tests/data/test_data_review_r2.py -q` | 18 | 0 | 18 | 0 |
| `uv run mypy --strict tests/data/test_data_review_r2.py` | clean ("no issues found in 1 source file") | | | |
| `uv run ruff check tests/data/test_data_review_r2.py` | clean | | | |

Failure line per test, in file order (each an `AssertionError` on a data assertion or a `Path.exists` check):

- `test_r2_1_scenario_walking_aid_rows_allow_lower_limb_diagnoses_only` (R2-1): 8 non-lower-limb codes on the crutches and cane rows (S52501A, S42001A, S62101A, S6000XA, M2550, M5450)
- `test_r2_1_clean_walking_aid_claims_carry_lower_limb_diagnoses_only` (R2-1): 11 clean walking-aid claims carry non-lower-limb codes (for example 000029, 000052, 000079)
- `test_r2_2_g0438_is_billed_at_most_once_per_member` (R2-2): G0438 more than once for ZZM000000008 and ZZM000000033
- `test_r2_2_wellness_visits_are_at_most_once_in_any_365_days` (R2-2): G0438 or G0439 pairs closer than 365 days for ZZM000000033, ZZM000000008, ZZM000000018
- `test_r2_2_yearly_wellness_visit_never_precedes_the_first_visit` (R2-2): ZZM000000018 has G0439 before its first G0438
- `test_r2_2_colonoscopy_and_other_screening_are_at_most_once_per_365_days` (R2-2): 21 screening pairs closer than 365 days across 14 members
- `test_r2_2_prostate_screening_is_at_most_once_per_365_days` (R2-2): prostate pairs closer than 365 days for ZZM000000018 (three), ZZM000000032, ZZM000000008, ZZM000000036
- `test_r2_3_scenario_pelvic_exam_row_does_not_list_the_mammogram_code` (R2-3): the `pelvic-breast-exam` row lists Z1231
- `test_r2_3_clean_claims_never_pair_pelvic_exam_with_the_mammogram_code` (R2-3): 000056 and 000104 carry G0101 with Z1231
- `test_r2_4_scenario_portable_xray_rows_are_not_hospital_pos_or_concussion` (R2-4): the Q0092 rows allow POS 21 and 22 and S060X0A
- `test_r2_4_clean_claims_keep_q0092_out_of_hospital_pos_and_concussion` (R2-4): 000018, 000064, 000115, 000125, 000135
- `test_r2_5_pneumococcal_rows_start_at_50_unless_a_risk_condition_is_listed` (R2-5): `pneumonia-shot` min_age 19 with Z23 only
- `test_r2_5_clean_pneumococcal_claims_under_50_carry_a_risk_condition` (R2-5): 000192 (age 43) and 000196 (age 23) carry Z23 only
- `test_r2_6_cane_rows_under_40_list_only_injury_diagnoses` (R2-6): the walking-cane rows from age 18 list M2550 and M5450 with injuries
- `test_r2_6_clean_cane_claims_under_40_carry_an_injury` (R2-6): 000079 (age 23) and 000102 (age 23) carry M2550 only
- `test_load_scenario_table_has_a_story_column` (LOAD): the header has no `story` column
- `test_load_scenario_table_has_at_most_40_rows` (LOAD): 96 rows; the limit is 40
- `test_load_no_scenario_row_lists_more_than_8_diagnosis_codes` (LOAD): 39 rows list more than 8 diagnosis codes

Notes for the data cell:

1. R2-1 and R2-6 conflict as the review writes them. R2-6 proposes `M2550|M5450` from age 50, but R2-1 allows only lower-limb codes on walking aids, and M2550 and M5450 are not lower-limb. The R2-1 tests follow R2-1; the R2-6 tests check only the age-and-injury rule.
2. The screening set is G0121, G0101, Q0091 and every procedures_fictional.csv code whose description says "screening" (10 codes today). Read that way, the 365-day rule fails for 14 members, more than the review's examples.
3. R2-7 to R2-10 (low) are not tested.
4. The R1 suite (`tests/data/test_data_review_r1.py`) now passes 19 of 19 on the regenerated data. The "Data review R1" section above records its red state at the time it was written.

## Data review R2: ASK items (green cell)

Round 2 result: 16 of 18 R2 tests pass. Two stay red and need a ruling; neither is a data bug.

- ASK-R2-A `test_load_scenario_table_has_at_most_40_rows`: `scenarios.csv` has 71 rows (28 scenarios). Two passing tests force more than 40: R1 requires one `procedure_code` per row, and the fixture test requires all 55 fee-schedule codes on clean claims, so at least 55 rows. Options: allow `|`-separated procedure codes in one row (changes the R1 matcher and the generator) or lift the cap to about 75.
- ASK-R2-B `test_load_scenario_table_has_a_story_column`: the R1 test pins the header to exactly seven columns, so `story` cannot join `scenarios.csv`. The stories (28 plain sentences, one per scenario id) are in `data/plan/scenario_stories.csv` (`scenario_id,story`), generated and `--check`ed. Ruling needed: widen the R1 header test, or accept the companion file.

## Data review R3 (`spec/DATA-REVIEW-R3.md`, findings R3-1 to R3-7, R3-12, R3-14)

File: `tests/data/test_data_review_r3.py`. Reads committed data only; nothing edited, nothing committed.
`spec/MUTATIONS.md` was not read.

| Command | Collected | Passed | Failed | Skipped |
|---|---:|---:|---:|---:|
| `uv run pytest tests/data/test_data_review_r3.py -q` | 9 | 0 | 9 | 0 |
| `uv run mypy --strict tests/data/test_data_review_r3.py` | clean ("no issues found in 1 source file") | | | |
| `uv run ruff check tests/data/test_data_review_r3.py` | clean | | | |

Failure line per test, in file order:

- `test_r3_1_g0008_and_g0009_are_at_most_once_per_member_per_365_days` (R3-1): ZZM000000010 has G0009 on 000169 and 000218, five days apart
- `test_r3_2_a_clean_claim_bills_at_most_one_walking_aid` (R3-2): 4 clean claims bill two walking aids (000066, 000157, 000177, 000202)
- `test_r3_3_yearly_wellness_needs_an_earlier_first_visit_or_age_over_65` (R3-3): the `wellness-yearly-visit` row has min_age 65; ZZM000000009 has G0439 on 000108 with no earlier G0438 at age 65
- `test_r3_4_frames_are_bought_at_most_once_per_member_per_365_days` (R3-4): ZZM000000030 has V2020 on 000036 and 000234
- `test_r3_5_office_visit_and_screening_lines_bill_one_unit` (R3-5): 10 office or screening lines bill more than one unit (for example 000193 ZZ310 at 4)
- `test_r3_6_catheter_tray_is_for_retention_not_cystitis_alone` (R3-6): the urinary-tray row lacks R339 and lists N30; 8 problems in total, including 000088, 000106, 000141
- `test_r3_7_b12_injection_needs_a_b12_diagnosis` (R3-7): the b12-shot row lists D649 with no B12 code; 000195 and 000201 bill J3420 on D649 only
- `test_r3_12_deductible_met_never_exceeds_the_plan_deductible` (R3-12): 6 QF-PLUS members show 100000 met against a plan deductible of 50000
- `test_r3_14_licences_name_data_plan_and_data_fixtures` (R3-14): data/LICENSES.md does not name data/plan or data/fixtures

Not tested, by record:

1. Prose-only or low items with no checkable rule: R3-8, R3-9, R3-10, R3-13, R3-16, R3-17.
2. R3-11, edge cases outside the scenario table: deliberate per the coordinator's ruling, so not tested.
3. R3-15 (spec count of scenarios) and R3-18 (README and labels pointer): not in the round's list of checkable rules.
4. R3-3 reading: a G0439 is allowed with an earlier clean G0438, or when the member is 66 or over on the earliest wellness visit. The scenario row must start at 66. The review states both, and this follows it.
5. R3-12 reading: "the plan's deductible" is the largest deductible_cents among the plan's network rows (QF-PLUS: 50000). The stricter in-network reading (25000) would fail more members.
6. R3-5 tests the units rule only. The review's "at most one office code per claim" is not in this test.
