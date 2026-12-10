# Verification record for the reference-data layer (2026-12-09)

Environment: Python 3.12.3 venv with pytest and mypy 2.4.1. Test command: `pytest tests/data`.
Type check: `mypy --strict data/fetch/fetch_cms.py`.

## 1. Red run (tests written first; `data/` and `fetch_cms.py` did not exist)

Command: `pytest tests/data -q --continue-on-collection-errors`

```
=========================== short test summary info ============================
FAILED tests/data/test_hcpcs.py::test_row_count_and_header - FileNotFoundErro...
FAILED tests/data/test_hcpcs.py::test_no_cpt_and_no_cdt_content - FileNotFoun...
FAILED tests/data/test_hcpcs.py::test_known_rows - FileNotFoundError: [Errno ...
FAILED tests/data/test_hcpcs.py::test_dates_and_description_limits - FileNotF...
FAILED tests/data/test_icd10cm.py::test_row_counts_per_year - FileNotFoundErr...
FAILED tests/data/test_icd10cm.py::test_codes_are_unique_within_a_year - File...
FAILED tests/data/test_icd10cm_diff.py::test_diff_counts_match_findings - Fil...
FAILED tests/data/test_icd10cm_diff.py::test_known_diff_rows - FileNotFoundEr...
ERROR tests/data/test_provenance.py
ERROR tests/data/test_icd10cm.py::test_fy2026_billable_counts_by_length_match_findings
ERROR tests/data/test_icd10cm.py::test_row_shape_and_dot_rule - FileNotFoundE...
ERROR tests/data/test_icd10cm.py::test_known_codes_billable_versus_header - F...
ERROR tests/data/test_icd10cm.py::test_validity_depends_on_the_code_set_year
ERROR tests/data/test_icd10cm.py::test_every_kept_header_has_a_billable_descendant
ERROR tests/data/test_icd10cm_diff.py::test_diff_agrees_with_the_year_tables
8 failed, 7 errors in 0.20s
```

(`test_provenance.py` fails at import: `ModuleNotFoundError: No module named 'fetch_cms'`; the rest fail on missing TSV files.)

## 2. Green run (after `fetch_cms.py fetch` then `build`)

```
.....................                                                    [100%]
21 passed in 1.46s
```

`mypy --strict data/fetch/fetch_cms.py`: Success: no issues found in 1 source file.

## 3. Findings and one test correction made after the red run

* **FINDINGS counts reproduce.** Billable FY2026 codes by length 3:214, 4:5,398, 5:7,143, 6:10,479, 7:51,485
  (total 74,719) match FINDINGS section 3 exactly. FY2027 has 74,879 billable codes.
* **Diff: 190 added, 30 deleted: matches FINDINGS.** Also 4 revised (L02232, L03312, L03322, Z2914). Of the 30
  deleted, 15 remain as headers in FY2027 (the code was expanded, e.g. D691 to D6911/D6919) and 15 are gone.
  "Added" and "deleted" are over billable codes; over all order-file rows the net would be 238 and 21, so the
  FINDINGS figure is the billable one.
* **Test corrected after red:** the first HCPCS test (and builder guard) rejected any descriptor containing the word
  CPT. The real file has CMS abbreviations such as `G8433 "Scr for dep not cpt doc rsn"` and the drug
  `C9307 "Inj linvoseltamab-gcpt 1 mg"`, which are not AMA content. The guard now rests on the code shape
  (letter plus four digits, no D-series) plus "no five-digit number in a descriptor". The assertion was
  weakened on evidence, not to get green: the code-shape check is what excludes CPT.
* **No skipped tests.** `test_rebuild_from_cached_downloads_is_byte_identical` ran against `data/fetch/.cache`
  and passed (rebuild is byte-identical to the vendored files).
* **Pinning behaviour checked by hand.** Re-running `fetch` against the cache: `rc=0`, `verify: ok`. With a
  one-byte-altered cache copy: `fetch` exits 2 with "downloaded sha256 ... != pinned ...", and `verify` reports
  "cached zip does not match the pinned sha256".
* **Size:** `data/` is about 12.8 MB (ICD tables 6.15 + 6.17 MB, HCPCS 0.50 MB, diff 0.01 MB), about 7% over the
  "about 12 MB" target after the documented cut; see `LICENSES.md`.
* **Licence quotes.** Each quote in `LICENSES.md` was re-checked (whitespace-normalised substring match) against
  the captured pages in `research/claims-domain-2026-12/sources/` (spans S63, S43, S64, S19, S20, S80, plus the
  ADA/CDT sentence from the HCPCS record layout): all found.

## 4. Regenerate

```
python data/fetch/fetch_cms.py fetch    # downloads to data/fetch/.cache (git-ignored), pins url/date/sha256
python data/fetch/fetch_cms.py build    # writes the four TSVs and pins their sha256
python data/fetch/fetch_cms.py verify
```

## Independent verifier rerun (2026-12-09, clean clone at 94f0096)

- `pytest tests/data -q -rs`: 20 passed, 0 failed, 1 skipped, 21 collected. The skip is
  `test_rebuild_from_cached_downloads_is_byte_identical`: `data/fetch/.cache/` is git-ignored, so a clean clone
  cannot run it. The earlier "21 passed" holds only on the builder's machine with the cache present.
- `mypy --strict data/fetch/fetch_cms.py`: clean.
- CPT guard: a planted `99213` row in the HCPCS table turned the test red. Residual gap: AMA descriptor text with
  no digits and no "cpt" word is not detected.
- Code shape: 19 FY2026 and 26 FY2027 codes start `QA` (second character a letter, e.g. `QA00101`), straight from
  the CMS order file. Any format check or law that assumes letter-digit at positions 1-2 is wrong for these.
  Not yet covered by a test; to be stated in the coding laws (wave 2, COD lane).
