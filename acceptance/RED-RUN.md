# RED run: Wave 1, cell 1.1 (CON-1, CON-2, CON-3) and cell 1.3 (G-3)

Revision: `a2978c8` plus uncommitted red-cell files (`acceptance/`, `libs/contract-java/src/test/`). No product code,
no schemas, no examples were written. Nothing committed.

## Commands and counts

| Command | Collected | Passed | Failed | Skipped |
|---|---:|---:|---:|---:|
| `UV_OFFLINE=1 uv run --frozen pytest acceptance -q -rA` | 6 | 2 | 4 | 0 |
| `UV_OFFLINE=1 uv run --frozen mypy --strict acceptance/test_contract.py acceptance/test_global.py` | clean ("no issues found in 2 source files") | | | |
| `./mvnw -o -q -pl libs/contract-java test` | 4 (3 new, plus the existing `VersionTest`) | 1 | 3 | 0 |

The 2 passing Python tests are the G-3 self-tests (`test_detector_flags_planted_real_npi`,
`test_detector_flags_planted_five_digit_code`). They test the detector in the acceptance file, not the product, so they
are green by design.

## One failure line per law

- **CON-1** (py `test_con1_examples_validate_and_round_trip`): `AssertionError: claims_contract.canonical does not exist yet`
- **CON-1** (java `Con1RoundTripTest.everyExampleRoundTrips`): `AssertionFailedError: lab.claims.contract.CanonicalJson does not exist yet`
- **CON-2** (py `test_con2_canonical_forms`): `AssertionError: claims_contract.canonical does not exist yet`
- **CON-2** (java `Con2CanonicalFormTest.canonicalForms`): `AssertionFailedError: lab.claims.contract.CanonicalJson does not exist yet`
- **CON-3** (py `test_con3_earlier_sections_unchanged`): `AssertionError: claims_contract.canonical does not exist yet`
- **CON-3** (java `Con3AppendOnlyTest.earlierSectionsUntouched`): `AssertionFailedError: lab.claims.contract.CanonicalJson does not exist yet`
- **G-3** (py `test_g3_no_shipped_identifier_is_real`): `AssertionError: G-3: fictional NPIs not shipped yet, so a clean scan proves nothing; missing ['1900000036']`

Red-for-the-right-reason caveat: on an empty skeleton every CON test stops at its first assertion, the existence of the
product entry point. None reaches the law's value assertion yet. That is the honest red, and each message names the law.
The G-3 scan itself is clean: no real-valid NPI, no five-digit code and no bad member ID in the shipped files. The
red comes from the coverage guard, because a clean scan of a repository with no fictional identifiers would pass
vacuously.

## ASK (owner decisions; nothing asserted on either reading)

1. **Entry-point names.** The spec names none. The tests assume `claims_contract.canonical.roundtrip(schema, text)` and
   `normalize_code(raw)`, and `lab.claims.contract.CanonicalJson.roundTrip(String, String)` and `normalizeCode(String)`.
   Green must provide these names, or the owner renames them here and in the tests.
2. **G-3 scope.** ONTOLOGY G-3 says "walks every tracked file". The scan excludes `spec/` and `tools/` (build-side only,
   ARCHITECTURE.md §6). Reason: `spec/` quotes the law's No example (a real-valid NPI, not repeated here) and other non-fictional-looking values. Also
   excluded: `mvnw` and `mvnw.cmd`, because they hold a 10-digit Maven constant (2 to the 32nd), not an NPI. Owner to confirm the scope.
3. **G-3 file path.** ONTOLOGY G-3 names `acceptance/test_global.py::test_g3_no_shipped_identifier_is_real`. The brief
   asked for `acceptance/test_global.py`. Built as the brief says. ONTOLOGY needs updating or the file moving.
4. **G-3 coverage guard (a design choice, not in the law's text).** The test also requires `1900000010` (G-3 Yes),
   `1900000028` and `1900000036` (DATA.md §3, §5) to be shipped, plus one member ID. Without this, the test is green on
   an empty repository. Owner to confirm.
5. **G-3 rules not automated.** (a) The procedure-code rule (HCPCS Level II shape, or `ZZ[0-9]{3}`) is not checked;
   "five-digit" is checked only under code and procedure fields (JSON keys, CSV/TSV columns). (b) Prose in Markdown and
   code is not scanned for identifiers.
6. **CON-2 coverage gaps.** The "a record that overwrites raw" No needs a stage, so it waits for wave 2 or 3. The
   dotted-code No is covered in Python only: the Java side has no JSON Schema validator in its pom, and adding one is a
   build change.
7. **Type stub.** `jsonschema` has no types in the lock, so `test_contract.py` carries `# type: ignore[import-untyped]`.
   Adding `types-jsonschema` would make that line unused. Owner to choose.
8. **Fixture bytes.** The fixtures are canonical JSON (keys sorted, no spaces, one record per line, trailing LF), taken
   from G-5 and CON-1. The byte form is my reading of G-5, not an example from the law.

## Orchestrator rulings (2026-12-09)

- ASK 3: renamed to `acceptance/test_global.py`, the name ONTOLOGY.md G-3 gives (spec wins over the brief).
- ASK 2: excluding `spec/` and `tools/` is accepted: ARCHITECTURE.md §6 keeps both out of the learner repository.
  When the learner repository is cut, G-3 runs on every tracked file of that cut.
- ASK 4: coverage guard accepted. Checked: 1900000010, 1900000028 and 1900000036 all fail the NPI Luhn check
  with prefix 80840, so they are invalid as real NPIs.
- ASK 1: entry-point names stand; green matches them.
- Caveat kept on record: the CON tests are red at the missing entry point, not yet at a law value. The verifier must
  confirm, after green, that each CON test fails on a planted wrong value (e.g. non-canonical key order).
