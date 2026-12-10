# Wave 2 rulings: the five product lanes (2026-12-09)

Design review of every ASK in `parts/{coding,intake,edits,adjudication,audit}/RED-RUN.md`. The reviewer wrote no product
code, no test and no data, and did not read `MUTATIONS.md`. 40 rulings: R-1 is the cross-lane convention, R-2 to R-34
answer the 33 ASK items in lane order, R-35 to R-40 are gaps the reviewer found that a green builder would otherwise have
to guess. Law IDs are unchanged and the law count is still 29.

How to read an entry: **ASK** is the red cell's item; **Ruling** is binding; **Reason** is one line; **Files** are the
spec files this review changed; **Tests** are the changes the lane's red cell makes before green starts ("none" means
the tests already assert the ruling). Two rules decided most entries: take the reading that is smaller for a learner
working with Copilot, and where the data already takes a side, the spec moves to the data.

Spec files changed by this review: `spec/ONTOLOGY.md` (G-1, G-5, G-6, INT-1 to INT-3, COD preamble, COD-2, COD-3, EDT
preamble, EDT-1, EDT-2, ADJ preamble, ADJ-2 to ADJ-4, AUD-1, AUD-2), `spec/ARCHITECTURE.md` §4 (CLI table and the
convention under it), `spec/DATA.md` (§10, a pointer). No data file changes. No contract file changes.

---

## Cross-lane

### R-1 One CLI convention for the five stages
- **Lane**: all. **ASK**: intake 1 and 2, edits 2, adjudication 1, audit 2 and 8, coding 1 (the CLI half of each).
- **Ruling**:
  - Records in on stdin, records out on stdout, one canonical JSON record per line; logs on stderr. No positional arguments.
  - `--reference DIR` for intake and coding (default `data`): intake reads `DIR/hcpcs/hcpcs2027-jan.tsv` and
    `DIR/plan/procedures_fictional.csv`; coding reads `DIR/icd10cm/releases.json` (and the files it names) and
    `DIR/mce/age_edits.tsv`.
  - `--plan DIR` for edits, adjudication and audit (default `data/plan`). The edits flag was `--tables`; it is now `--plan`.
  - `--rejects FILE` for intake and coding only, required, opened for append, created if missing. Edits and
    adjudication deny lines and audit adds findings; none of the three refuses a claim, so none takes the flag.
  - `--profile {fictional,production}` for intake only (default `fictional`).
  - Exit codes: **0** when the run finished, whatever was refused or denied; **2** for a usage error; **1** for anything
    else (unreadable table, an input line that is not a record of the stage's input shape). The stderr message names the
    input line number or the flag and carries no claim content (G-4).
  - Python: console scripts `claims-intake`, `claims-coding`, `claims-audit`, each `claims_<part>.cli:main` with
    `main(argv: list[str] | None = None) -> int`, declared under `[project.scripts]` in the part's `pyproject.toml`.
  - Java: `lab.claims.edits.EditsCli.main(String[])` and `lab.claims.adjudication.AdjudicationCli.main(String[])`.
    `System.exit` is called only with a non-zero code.
- **Reason**: one shape to learn, and it is the one `ARCHITECTURE.md` §4 already drew for four of the five.
- **Files**: `ARCHITECTURE.md` §4.
- **Tests**: listed per lane below (edits smoke is rewritten; audit and intake pass their directory flag).

---

## Coding lane (`parts/coding/RED-RUN.md`)

### R-2 Entry-point names (coding ASK 1)
- **Ruling**: the red cell's names stand, with two changes forced by other spec text. `ARCHITECTURE.md` §6 has no
  `registry.py`, and `LABS.md` F1 has the learner edit `codeset.py` and `validate.py` and names `CodeSetRegistry.release_for`
  and `validate_dx`. So:
  - `claims_coding.normalize.normalize(raw: str) -> str`
  - `claims_coding.codeset.is_billable(code: str, table: Path) -> bool` (a table file is read at most once per process)
  - `claims_coding.codeset.load_registry(reference: Path) -> CodeSetRegistry`
  - `CodeSetRegistry.releases: tuple[Release, ...]` in effective-date order; `Release` has `id: str`, `effective: str`, `table: Path`
  - `CodeSetRegistry.release_for(dos: str) -> Release | None`
  - `claims_coding.validate.validate_dx(code: str, dos: str, registry: CodeSetRegistry) -> str | None`
  - `claims_coding.sequencing.sequence_law(codes: list[str]) -> str | None`
  - `claims_coding.age.age_on(dob: str, dos: str) -> int` and `claims_coding.age.age_law(code: str, dob: str, dos: str, edits: Path) -> str | None`
  - `claims_coding.cli.main`, console script `claims-coding`.
  Every check returns the refusing law ID or `None`. Dates are `YYYY-MM-DD` strings at these boundaries.
- **Reason**: the F1 lab's three files and two names are already written down; a learner must find them where the lab says.
- **Files**: none.
- **Tests** (`acceptance/test_coding.py`): module `claims_coding.registry` becomes `claims_coding.codeset` in both COD-3
  registry tests and the header docstring; `check_diagnosis` becomes `validate_dx` in the same places.

### R-3 Which law refuses a release-driven header or absence (coding ASK 2)
- **Ruling**: a code not billable in the release in force on the DOS is refused with **`COD-3`** when it is billable in
  another release listed in `releases.json`, and with **`COD-2`** when it is billable in none. Both use reason
  `CODE-010`. So `M722` on 2026-10-01, `M7221` on 2026-09-30, `I420` on 2026-11-15 and `I4201` on 2026-08-20 are `COD-3`;
  `S72001`, `T360X1` and `A00` are `COD-2` on any date. A DOS before the first release has no release:
  `release_for` returns `None` and `validate_dx` returns `COD-3`.
- **Reason**: it is three lines in `validate_dx`, it tells the submitter "real code, wrong date" apart from "never
  billable", and it is exactly how `data/fixtures/labels.jsonl` already labels the seven cases (3 and 4).
- **Data or law**: the law moves; no data changes. `reason_codes.csv` keeps `CODE-010` with law `COD-3`; G-6 now says
  the record's `law` is the authority and the table's column names the owner of the wording.
- **Files**: `ONTOLOGY.md` COD-2 (Law), COD-3 (Law, No), G-6 (Law).
- **Tests** (`test_cod3_validity_follows_date_of_service`): the four `is not None` assertions become `== "COD-3"`. Add
  `validate_dx("S72001", "2026-10-01", registry) == "COD-2"` and `validate_dx("A00", "2026-09-30", registry) == "COD-2"`.
  Add `registry.release_for("2025-09-30") is None` and `validate_dx("E119", "2025-09-30", registry) == "COD-3"`
  (`E119` is billable, `fy2026.tsv:4294`).

### R-4 The single-release test name (coding ASK 3)
- **Ruling**: `test_cod3_single_release_form` is added to COD-3's Test field, first of three. General rule for every
  lane: the Test field names the law's anchor tests; a lane may add further tests in the same file or class without
  an `ONTOLOGY.md` entry. This one is listed because build step 2.3 gates on it.
- **Reason**: step 2.3 needs a named green of its own to make the F1 start state real.
- **Files**: `ONTOLOGY.md` COD-3 (Test). **Tests**: none.

### R-5 CLI smoke slice (coding ASK 4)
- **Ruling**: confirmed: `contracts/examples/claim.01.json` and `claim.02.json`. The matching outputs exist
  (`coded-claim.01.json`, `coded-claim.02.json` are those two records plus `coding`), so the smoke test has an oracle.
- **Reason**: a CLI that prints nothing must not pass its smoke test.
- **Files**: none.
- **Tests** (`test_cli_smoke_runs_on_fixture_slice`): also assert that stdout is exactly the text of `coded-claim.01.json`
  followed by `coded-claim.02.json` (each file already ends in a line feed), and that the rejects file is absent or empty.

### R-6 `QA00101` (coding item 5, recorded "not an ASK")
- **Ruling**: confirmed as asserted. Position-2 letters are data; only the table decides.
- **Reason**: COD-1 and COD-2 as written. **Files**: none. **Tests**: none.

---

## Intake lane (`parts/intake/RED-RUN.md`)

### R-7 Entry point (intake ASK 1)
- **Ruling**: console script `claims-intake` = `claims_intake.cli:main`, flags per R-1. Modules are the six of
  `ARCHITECTURE.md` §6. One function per law, law ID in its docstring, so a learner can find it:
  `npi.check_npi(npi: str, profile: str) -> bool` (INT-1), `dedupe.duplicate_key(claim, line) -> tuple` (INT-2),
  `parse.to_cents(text: str) -> int | None` (INT-3 amount), `procedure.is_active(code: str, dos: str) -> bool` on a
  loaded table object (INT-3 code). Field mapping (FHIR path to record) lives in `parse.py`.
- **Reason**: black-box tests fix the CLI; labs B6 and B7 need the law functions to have findable names.
- **Files**: `ARCHITECTURE.md` §4.
- **Tests** (`acceptance/test_intake.py::_run`, `parts/intake/tests/test_cli_smoke.py`): pass `--reference` with the
  repository's `data` directory, so the tests do not depend on the working directory.

### R-8 Exit code on refusals (intake ASK 2)
- **Ruling**: confirmed: 0. See R-1 for 1 and 2.
- **Reason**: a refusal is a result, not a failure (G-6). **Files**: `ARCHITECTURE.md` §4. **Tests**: none.

### R-9 Table date columns (intake ASK 3; "INT dates semantics")
- **Ruling**: a code is active when `start <= DOS` and (`end` is empty or `DOS <= end`), both ends inclusive. `start` and
  `end` are `added` and `terminated` in the HCPCS table and `effective_date` and `termination_date` in
  `procedures_fictional.csv`. The HCPCS column `effective` is not read: it is the date of the row's last change
  (`C5271` has `effective` 2026-01-01 and `terminated` 2025-12-31, `hcpcs2027-jan.tsv:1095`).
- **Reason**: one rule for two tables; the law's own example fails under any reading that uses `effective`.
- **Data or law**: the law text moves; column names stay as built.
- **Files**: `ONTOLOGY.md` INT-3 (Law).
- **Tests** (`test_int3_amounts_exact_and_codes_from_table`): add three claims on `ZZ900`
  (`procedures_fictional.csv:42`, 2024-01-01 to 2026-09-30): DOS 2026-09-30 accepted; DOS 2026-10-01 refused with
  `INT-3`, `INTK-003`; DOS 2023-12-31 refused the same way.

### R-10 Derived cases (intake ASK 4)
- **Ruling**: all five are confirmed as correct readings of the law text: rendering NPI in the key; "every line
  matches" read literally against the set of line keys already accepted in the run; `"185.5"` gives 18550; the two
  `C5271` boundaries; the two cross-profile refusals. Also ruled: INT-1 checks both the billing and the rendering NPI.
- **Reason**: each follows from the statement with no second reading.
- **Files**: `ONTOLOGY.md` INT-1 (Law), INT-2 (Law).
- **Tests** (`test_int1_check_digit_is_enforced`): add one case, billing `1900000010` and rendering `1900000020`,
  refused with `INT-1`, `INTK-001`.

### R-11 INT-1's real-valid No example (intake ASK 5)
- **Ruling**: the example is replaced in `ONTOLOGY.md` by `1900000020`, the value the test already uses (fictional
  digit 8, real digit 1, so it fails both checks). This closes data review R1 F-11 for that value.
- **Reason**: a No example for "wrong digit" must not be a valid real identifier.
- **Files**: `ONTOLOGY.md` INT-1 (No). **Tests**: none.

### R-12 One CLI call per INT-1 case (intake ASK 6)
- **Ruling**: confirmed. The batch for INT-2 is the input of one run; the first claim in input order is kept; the
  billing NPI is not in the key.
- **Reason**: the law lists the key; adding a field to help a test would change the law.
- **Files**: `ONTOLOGY.md` INT-2 (Law), G-5 (Law: intake and audit read the whole input file). **Tests**: none.

### R-13 Style (intake ASK 7)
- **Ruling**: tests (`acceptance/`, `parts/*/tests`) meet the root dev tools: ruff and `mypy --strict`, as written.
  Intake **product** code is written in the intake house style of `ARCHITECTURE.md` §8 from the start (flake8, 120
  columns, no formatter, partial hints), as `BUILD-PLAN.md` wave 2 says. The green cell does not tidy it to the
  coding team's standard; that is exercise X1.
- **Reason**: the divergence is lab material; the tests are not.
- **Files**: none. **Tests**: none.

---

## Edits lane (`parts/edits/RED-RUN.md`)

### R-14 Java entry point (edits ASK 1)
- **Ruling**: confirmed: `public static String editClaim(String codedClaimJson, Path planDir)` on
  `lab.claims.edits.EditsCli`, returning one canonical edited-claim record with no line feed. `main` reads lines and
  calls it. The same shape is used in adjudication (R-18): record first, plan directory second, `Path` for the directory.
  Classes are the five of `ARCHITECTURE.md` §6. `MueTable.limitFor(String code, LocalDate dos)` returns an empty
  `OptionalInt` only when the code has no row (EDT-3 names it). Each law's decision is one method under 40 lines with
  the law ID in its Javadoc (`ARCHITECTURE.md` §10.1 rule 3); the builder names the rest.
- **Reason**: the red cell's name fits §6; one signature shape across both Java parts.
- **Files**: none. **Tests**: none (`EditsSeam` already looks for this method).

### R-15 CLI argument form (edits ASK 2)
- **Ruling**: not positional. `EditsCli --plan <dir>`, stdin to stdout, no `--rejects` (R-1).
- **Reason**: R-1.
- **Files**: `ARCHITECTURE.md` §4.
- **Tests** (`EditsCliSmokeTest`): run `EditsCli --plan <data/plan>` in the child JVM with the two coded-claim examples
  on stdin (as `AdjudicationCliSmokeTest` does); assert exit 0 and that stdout is exactly `edited-claim.01.json`
  followed by `edited-claim.02.json`. Drop the three positional arguments and the class comment about them.

### R-16 EDT-1 or EDT-2 on a standing denial (edits ASK 3)
- **Ruling**: `DATA.md` §7.3 is now the law text. A column-two denial is `EDT-2` with `PLAN-111` when either line of
  the pair carries a modifier from `bypass_modifiers.csv` and the denial stands (indicator 0 or 9); it is `EDT-1` with
  `PLAN-110` when neither line does. A modifier outside the list is not a bypass modifier.
- **Reason**: the label then says what the submitter tried, and it is how `data/fixtures/labels.jsonl` already labels the two EDT-2 claims.
- **Data or law**: the law moves; no data changes.
- **Files**: `ONTOLOGY.md` EDT-1 (Law), EDT-2 (Law, No).
- **Tests** (`Edt2ModifierTest`): in `bypassRequiresIndicatorOne` and `indicatorNineGrantsNothing`, `assertDenied(x, 2)`
  becomes `assertDeny(x, 2, "EDT-2", "PLAN-111")`; delete `EditsSeam.assertDenied`. Add to `bypassRequiresIndicatorOne`:
  `ZZ120` with `XS` and `ZZ121` with no modifier, DOS 2026-11-11: line 1 passes, line 2 is `EDT-2`, `PLAN-111`.

### R-17 Cross-claim scope of EDT-1 and EDT-3 (edits ASK 4)
- **Ruling**: none. Every edit looks at the lines of one claim. "Same member, same DOS" means lines of that claim with
  the same DOS. The five EDT-3 fixture claims are each over their limit inside one claim, so no data changes.
- **Reason**: G-5, and a per-claim function is what a learner can test with one record.
- **Files**: `ONTOLOGY.md` EDT preamble, G-5. **Tests**: none in edits (the signature enforces it). Audit: see R-40.

---

## Adjudication lane (`parts/adjudication/RED-RUN.md`)

### R-18 Entry-point seams (adjudication ASK 1)
- **Ruling**: `Adjudicator` is not created: `ARCHITECTURE.md` §6 lists six classes and it is not one of them.
  - `public static String adjudicateClaim(String editedClaimJson, Path planDir)` on `lab.claims.adjudication.AdjudicationCli`
  - `public static com.sun.net.httpserver.HttpServer start(Path planDir, int port)` on `HttpMain`, returning a started
    server; `HttpMain.main` takes `--plan DIR` (default `data/plan`) and `--port N` (default 8080). `POST /v1/adjudicate`
    answers 200 with the record; another method answers 405; a body that is not an edited-claim record answers 400
    with no claim content.
  - `AdjudicationCli.main` per R-1.
- **Reason**: same shape as `EditsCli.editClaim`; no seventh file.
- **Files**: none.
- **Tests**: `AdjSupport.adjudicate` loads `lab.claims.adjudication.AdjudicationCli` and method `adjudicateClaim` with
  parameters `(String.class, Path.class)`, invoked as `(json, plan)`; update the class comment. `HttpMainSmokeTest`
  looks up `start` with `(Path.class, int.class)` and passes `AdjSupport.planDir()`.
  `AdjudicationCliSmokeTest` also asserts stdout is exactly `adjudicated-claim.01.json` followed by `adjudicated-claim.02.json`.

### R-19 Law ID on the `PLAN-145` adjustment (adjudication ASK 2)
- **Ruling**: law **`ADJ-2`**. The contract requires `law` on every adjustment, so "no law" is not available.
- **Reason**: ADJ-2 computes `allowed`; the write-off is that computation's remainder, and `reason_codes.csv` already says so.
- **Data or law**: the law text moves (ADJ-2 and ADJ-3 now say it); no data changes.
- **Files**: `ONTOLOGY.md` ADJ-2 (Law), ADJ-3 (Law, Yes).
- **Tests** (`Adj3BenefitsTest.memberShareIsMembGroupOnly`): replace the no-law assertion with
  `assertEquals("ADJ-2", plan145.path("law").asText())`.

### R-20 Zero-amount adjustments (adjudication ASK 3)
- **Ruling**: omitted, for every reason code (`PLAN-145`, `MEMB-201`, `MEMB-202`).
- **Reason**: the golden `adjudicated-claim.01.json` has none, and a zero entry is noise on a remittance.
- **Files**: `ONTOLOGY.md` G-6 (Law), ADJ-3 (Yes).
- **Tests** (`Adj3BenefitsTest.memberShareIsMembGroupOnly`): add the golden case, billed 18500: `adjustment(line, "PLAN-145")`
  is null and the line has exactly one adjustment.

### R-21 Which NPI selects the network (adjudication ASK 4; `DATA.md` §7.11 item 1)
- **Ruling**: the claim's **rendering NPI**, looked up in `providers.jsonl`; an NPI with no row is `out`. Wherever a
  law says "provider" it means `rendering_npi` (INT-2 and AUD-1 already do).
- **Reason**: one meaning of "provider" in the whole repository. In all 236 fixtures the two NPIs are equal, so no expected value moves.
- **Files**: `ONTOLOGY.md` ADJ-3 (Law).
- **Tests**: add `Adj3BenefitsTest.networkComesFromTheRenderingNpi`. Base `edited-claim.01`, real plan directory, member
  `ZZM000000017` (dob 2003-05-05; `members.jsonl:17`, `QF-STANDARD`, met 100000), one line billed 350.
  Billing `1900000010` (in) with rendering `1900000044` (out): `MEMB` total 123 (3500 bps). Billing `1900000044` with
  rendering `1900000010`: `MEMB` total 70 (350 at 2000 bps).

### R-22 Deductible met, per network (adjudication ASK 5)
- **Ruling**: a member has one met amount. Deductible remaining is `max(0, deductible_cents - deductible_met_cents)`,
  using the deductible of the benefit row that applies. It is used up line by line within one claim, in line order,
  and never carries to another claim; `members.jsonl` is never written. Deductible taken is `MEMB-201`, coinsurance
  `MEMB-202`, both law `ADJ-3`.
- **Reason**: it is what `DATA.md` §7.8 already assumed when it asked for two members at 100000, and it keeps the stage pure (G-5).
- **Files**: `ONTOLOGY.md` ADJ-3 (Law).
- **Tests**: `g2HalfCentWitnessRoundsHalfUp` uses the real plan directory and real member `ZZM000000017` instead of the
  hand-written `ZZM000000041`. Add `Adj3BenefitsTest.deductibleIsUsedUpAcrossTheLinesOfOneClaim`: member `ZZM000000009`
  (dob 1961-05-02; `QF-PLUS`, met 25000), billing and rendering `1900000044` (out: deductible 50000, 3000 bps, so 25000
  remains), two `ZZ120` lines at POS 11, DOS 2026-11-11, billed 18500 each, both `pass` in `edits`. Line 1: `MEMB-201`
  18500, no `MEMB-202`, paid 0. Line 2: `MEMB-201` 6500, `MEMB-202` 3600 (12000 at 3000 bps), paid 8400.

### R-23 ADJ-4 example against `members.jsonl` (adjudication ASK 6)
- **Ruling**: the example moves to the data. Yes: `ZZM000000016` (coverage 2025-01-01 to 2026-05-31), DOS 2026-05-31,
  payable; `ZZM000000013` (date of death 2026-03-15), DOS 2026-03-15, payable. No: `ZZM000000013`, DOS 2026-03-16, denied;
  `ZZM000000016`, DOS 2026-06-01, denied. A member with no row is not covered. `members.jsonl` is unchanged.
- **Reason**: every value in a law example must resolve in the tables (`DATA.md` §6 item 3).
- **Files**: `ONTOLOGY.md` ADJ-4 (Law, Yes, No).
- **Tests** (`Adj4EligibilityTest`): use `AdjSupport.planDir()`; delete `plan()` and, if now unused, `AdjSupport.tempPlan`
  and `realMembers`. Four cases with received date 2027-01-15: `ZZM000000016` (dob 1979-03-21) on 2026-05-31, no
  `PLAN-131` and `paid_cents > 0`; `ZZM000000013` (dob 1948-02-03) on 2026-03-15, no `PLAN-131` and no `denial`
  (paid is 0 here because the deductible takes the line; do not assert `paid_cents > 0`); `ZZM000000013` on 2026-03-16,
  `PLAN-131` with law `ADJ-4`, paid 0; `ZZM000000016` on 2026-06-01, `PLAN-131` with law `ADJ-4`.

### R-24 Boundary cases taken from law statements (adjudication ASK 7)
- **Ruling**: both stand (29 February 2028 plus one year is 28 February 2029; DOS after `coverage_end` is denied). The
  second is now example-backed by R-23.
- **Reason**: each is the law's own sentence. **Files**: none. **Tests**: none beyond R-23.

---

## Audit lane (`parts/audit/RED-RUN.md`)

### R-25 What a "column-two line" is (audit ASK 1; `DATA.md` §7.11 item 3)
- **Ruling**: reading A, stated exactly: a line whose procedure code is in the `column2` column of `ptp_pairs.csv`, in
  any row, whatever the pair's dates and whether or not the partner was billed.
- **Reason**: it needs no date logic and no denial logic in audit, and it is the only reading under which the built
  fixture fires: three of the seeded provider's six codes (`ZZ151`, `ZZ131`, `ZZ220`) belong to pairs that are not
  active on their dates.
- **Data or law**: the law moves; no data changes. G-1 gains one stated exception for this lookup.
- **Files**: `ONTOLOGY.md` AUD-1 (Law), G-1 (Law).
- **Tests** (`test_aud1_seeded_fires_twin_does_not`): add a second seeded provider, `1900000051`, with five one-line
  claims that nothing denies, each carrying `XS`: `ZZ221` on 2025-11-27, `ZZ151` on 2026-01-16, `ZZ300` on 2026-01-20,
  `ZZ131` on 2026-10-02, `ZZ141` on 2026-10-21 (the shapes of fixture claims 17, 42, 45, 136, 148). It is flagged.

### R-26 Where audit gets the pair table (audit ASK 2)
- **Ruling**: `claims-audit --plan <dir>` (R-1). The rules read `ptp_pairs.csv` and `bypass_modifiers.csv` from it and
  no other table. AUD-1's "reads only fields defined in the contract" becomes "contract fields plus these two tables".
- **Reason**: the bypass list is a table too, so audit needed the directory under every reading.
- **Files**: `ONTOLOGY.md` AUD-1 (Law); `ARCHITECTURE.md` §4.
- **Tests**: `_run_audit` in `acceptance/test_audit.py` and the smoke test pass `--plan` with the repository's `data/plan`.

### R-27 The 80 percent denominator (audit ASK 3)
- **Ruling**: claims. For one provider, N is the number of claims with a column-two line and B the number of those
  where a column-two line carries a bypass modifier. Fires when `B >= 5` and `100 * B >= 80 * N` (integers; 80 percent
  is inclusive). Claims with no column-two line are in neither count.
- **Reason**: the law's other threshold counts claims; one unit for both.
- **Files**: `ONTOLOGY.md` AUD-1 (Law).
- **Tests** (`test_aud1_seeded_fires_twin_does_not`): provider with 8 of 10: flagged. Provider with 7 of 9: not flagged.
  A flagged provider stays flagged when three claims with no column-two line (`ZZ310`) are added.

### R-28 The 5-claim boundary (audit ASK 4)
- **Ruling**: "at least 5" is B, the claims that carry the modifier. 5 of 5 fires; 4 of 4 does not.
- **Reason**: the law's words. **Files**: `ONTOLOGY.md` AUD-1 (No).
- **Tests**: a provider with 4 of 4 is not flagged (the 5 of 5 case is R-25's).

### R-29 A twin for units-ceiling (audit ASK 5)
- **Ruling**: the twin is a case in the acceptance test, not a fixture provider: a provider with two claims denied
  under `EDT-3` for `ZZ310` is not flagged. The rule counts claims, not lines: one claim with three denied lines counts once.
- **Reason**: no data regeneration; the fixture's three claims (186, 193, 236) then give exactly one finding, as designed.
- **Files**: `ONTOLOGY.md` AUD-1 (Law, No).
- **Tests** (`test_aud1_seeded_fires_twin_does_not`): provider with two such claims: no `units-ceiling` finding. Provider
  with one claim of three denied `ZZ310` lines (4, 4, 4): no finding.

### R-30 Where a provider-level finding is written (audit ASK 6)
- **Ruling**: identically on every claim in its evidence, and on no other claim. Every other record gets
  `"audit":{"findings":[]}`. A count of findings counts distinct findings, so the fixture target stays 2.
- **Reason**: it does not depend on input order, and the golden `audited-claim.02.json` already shows it.
- **Files**: `ONTOLOGY.md` AUD-2 (Law).
- **Tests**: in AUD-1, every seeded record's findings equal the one expected finding and every twin record's
  findings are `[]`. In AUD-2, each of the three output records carries the expected finding.

### R-31 Evidence set for bypass-saturation (audit ASK 7)
- **Ruling**: the B claims (those with a bypass modifier on a column-two line), sorted. Law `EDT-2`. For
  units-ceiling: the claims with a line of that code denied under `EDT-3`, sorted; law `EDT-3`.
- **Reason**: evidence is the claims a reviewer would pull.
- **Files**: `ONTOLOGY.md` AUD-1 (Law).
- **Tests** (`test_aud1_seeded_fires_twin_does_not`): the seeded finding equals
  `{"rule": "bypass-saturation", "law": "EDT-2", "evidence": <the six seeded IDs, sorted>}`, replacing the subset check.

### R-32 Console-script name (audit ASK 8)
- **Ruling**: `claims-audit` = `claims_audit.cli:main`. Modules `cli.py` and `rules.py` only (§6). In `rules.py`:
  `bypass_saturation(records, column_two: frozenset[str], bypass: frozenset[str])` and `units_ceiling(records)`, each
  returning findings and each with its law ID in the docstring. Audit product code starts in the audit house style of §8.
- **Reason**: §4 and §6 as written. **Files**: none. **Tests**: none.

### R-33 CLI smoke slice (audit ASK 9)
- **Ruling**: confirmed: the two adjudicated examples.
- **Reason**: the committed batch output does not exist until wave 3.
- **Files**: none.
- **Tests** (smoke test): besides `--plan`, assert the first output line equals `audited-claim.01.json` and the second
  has `audit.findings == []` (the golden `.02` finding needs claims 186 and 236, which are not in the slice).

### R-34 AUD-2 No example checked by the contract (audit ASK 10)
- **Ruling**: confirmed as written. **Reason**: the schema is the definition (CON-1). **Files**: none. **Tests**: none.

---

## Gaps found in review (no ASK was raised; ruled so green does not guess)

### R-35 A refused claim, and the order of checks
- **Ruling**: a refused claim is written only as a `reject` record to `--rejects`, never to stdout; `coding.status` is
  therefore always `accepted` in a stage's output. One reject per claim, with the first law that refuses it. Order:
  coding runs COD-2 and COD-3 over the diagnoses by `seq`, then COD-4, then COD-5; a claim's DOS for coding is its
  earliest line DOS. Edits judges EDT-1 and EDT-2 before EDT-3; the column-one line counts as billed even when another
  edit denies it; unit sums count every line. Adjudication keeps an edits denial (S-3), then checks ADJ-1, ADJ-2,
  ADJ-4 in that order. A denied line has `allowed_cents` 0, `paid_cents` 0, a `denial`, and exactly one `PLAN`
  adjustment equal to `billed_cents` with the same law and reason.
- **Reason**: law-number order is the one order nobody has to remember.
- **Files**: `ONTOLOGY.md` G-6, COD, EDT and ADJ preambles, EDT-1.
- **Tests**: edits adds `Edt1PtpTest.pairDenialIsJudgedBeforeTheUnitLimit` (`ZZ100` 1 unit and `ZZ101` 3 units, DOS
  2026-11-11: `ZZ101` is over its limit of 2 and is column two of an indicator-0 pair; line 2 is `EDT-1`, `PLAN-110`)
  and `Edt1PtpTest.chainedPairsDenyEachColumnTwo` (`ZZ100`, `ZZ101`, `ZZ102`, 1 unit each: line 1 passes, lines 2 and 3
  are `EDT-1`). Adjudication adds to the late case of `Adj1TimelyFilingTest`: `allowed_cents` 0, one adjustment, group
  `PLAN`, amount 18500, and `denial.law` `ADJ-1`. No fee row for the code is `PLAN-130` under `ADJ-2` (no test required).

### R-36 The third `releases.json` row must have a contract-valid ID
- **Ruling**: `coding.release_id` must match `^icd10cm-fy[0-9]{4}$`, which `icd10cm-fy2027-apr` does not. The loader
  test uses a third row `{"id": "icd10cm-fy2028", "effective": "2027-10-01", "file": "fy2028.tsv"}` (a copy of
  `fy2027.tsv`). This replaces the date in `DATA.md` §7.5; the property tested is the same.
- **Reason**: a test must not teach an ID the contract refuses.
- **Files**: `DATA.md` §10 (pointer).
- **Tests** (`test_cod3_validity_follows_date_of_service`): use that row; assert `release_for("2027-10-01").id ==
  "icd10cm-fy2028"` and `release_for("2027-09-30").id == "icd10cm-fy2027"`.

### R-37 `lines[].dx` (`DATA.md` §7.11 item 2)
- **Ruling**: the input has no path for it, so intake writes every diagnosis `seq` of the claim, ascending, on every
  line. Nothing downstream reads it. `item[].diagnosisSequence` stays out of the input schema.
- **Reason**: the contract requires the field, and every golden record with lines already looks like this (`"dx":[1]` on one diagnosis).
- **Files**: none (the intake green cell updates the note in `contracts/FHIR-MAPPING.md`).
- **Tests** (`acceptance/test_intake.py::_run`): validate every accepted record against `contracts/claim.schema.json`
  and every reject against `contracts/reject.schema.json`; in INT-3, assert `lines[0]["dx"] == [1]` for claim 151.

### R-38 `edits.tables_version`
- **Ruling**: one named constant, `EditsCli.TABLES_VERSION = "plan-2026.4"`, as in the golden records. No new data file.
- **Reason**: the contract requires the field and no table carries a version; R-15's smoke test pins the value.
- **Files**: none. **Tests**: none beyond R-15.

### R-39 Smoke tests have oracles
- **Ruling**: the two golden chains (`claim` to `coded-claim` to `edited-claim` to `adjudicated-claim` to
  `audited-claim`, `.01` and `.02`) were checked: each record is the previous one plus one section. Coding, edits and
  adjudication smoke tests compare stdout with them (R-5, R-15, R-18). Intake's smoke test uses the 236 fixtures.
- **Reason**: exit 0 alone passes an empty program.
- **Files**: none.
- **Tests** (`parts/intake/tests/test_cli_smoke.py`): assert 227 records on stdout and 9 in the rejects file (`DATA.md` §4:
  3 INT-1, 2 INT-2, 4 INT-3), 236 together.

### R-40 The audit test's units fixture must be a denial the edits stage can produce
- **Ruling**: under R-17 a one-line claim of 4 units of `ZZ310` (limit 6) is not denied. The hand-written records use
  7 units on the one line (billed `18600 * 7`), and the comment about summing across three claims goes.
- **Reason**: hand-written inputs must be states the pipeline can reach.
- **Files**: none.
- **Tests** (`acceptance/test_audit.py`): `ZZ310_UNITS = 7`; rewrite the two comments that describe a cross-claim sum.

---

## For the owner

Nothing blocks green. Two rulings are plan-policy choices the owner may want to reverse; each is one sentence of law and one test:

1. **R-21**: the rendering NPI, not the billing NPI, selects the network. The fixtures never separate the two. Confirmed 2026-12-10 (DECISIONS.md B-1).
2. **R-25**: AUD-1 counts a code as "column two" from the table alone, ignoring pair dates (a stated exception to
   G-1). The alternative is to regenerate the twelve audit fixture claims so that every pair is active on its date. Confirmed 2026-12-10 (DECISIONS.md B-2).

Noticed, not ruled (wave 3): P-3 replays the batch in two other input orders, and INT-2 keeps the first of two
duplicates in input order, so the rejected claim ID can differ between orders. The wave 3 reviewer must say what
"the same set of records" means for the two INT-2 pairs.

## Test changes by lane (index)

| Lane | Files | Rulings |
|---|---|---|
| coding | `acceptance/test_coding.py` | R-2, R-3, R-5, R-36 |
| intake | `acceptance/test_intake.py`, `parts/intake/tests/test_cli_smoke.py` | R-7, R-9, R-10, R-37, R-39 |
| edits | `EditsCliSmokeTest`, `Edt2ModifierTest`, `Edt1PtpTest`, `EditsSeam` | R-15, R-16, R-35 |
| adjudication | `AdjSupport`, `HttpMainSmokeTest`, `AdjudicationCliSmokeTest`, `Adj1TimelyFilingTest`, `Adj3BenefitsTest`, `Adj4EligibilityTest` | R-18, R-19, R-20, R-21, R-22, R-23, R-35 |
| audit | `acceptance/test_audit.py`, `parts/audit/tests/test_audit_cli_smoke.py` | R-25 to R-31, R-33, R-40 |

Every lane re-runs its red command after these edits and updates its `RED-RUN.md` counts before green starts.

## Orchestrator note after intake green

- **R-13 timing.** The intake green cell was briefed to pass `mypy --strict` and ruff, which conflicts with R-13. It
  wrote typed, clean code. Ruling: keep it. The intake house style (`ARCHITECTURE.md` §8) is planted with every
  other team's divergence in cell 5.5, in one measured pass, so the start tags still show §8 and the finding counts
  are measured once. `BUILD-PLAN.md` row 2.7 to 2.9 ("house style from the start") is superseded by this note.
- **R-37.** The `contracts/FHIR-MAPPING.md` note on `lines[].dx` is updated by the orchestrator (the green cell may
  not touch contracts).
- **Intake verifier follow-up ASKs (both answered by R-1 and the input schema).** A claim with zero lines fails
  `claim-input.schema.json` (`item` has `minItems: 1`), and `"185.00\n"` fails the `net.value` pattern
  `^[0-9]+(\.[0-9]+)?$` (a JSON Schema pattern is ECMA-262, where `$` matches only at the end of the input). Both are
  therefore "an input line that is not a record of the stage's input shape": exit 1, and nothing is written for that
  claim. Python's `re` `$` also matches before a trailing newline, so the parser must use `fullmatch` or `\Z`.
- **Coding ASK 6 (R-3 against ONTOLOGY COD-3 before the first release).** R-3's "`S72001` ... `COD-2` on any date"
  and COD-3's "a DOS before the first release ... is refused with `COD-3`" disagree for a non-billable code before
  the first release. The law text in `ONTOLOGY.md` wins: with no release in force, every code is refused with
  `COD-3`. R-3's examples hold for any date that has a release in force. (This supersedes the orchestrator's
  message to the red cell, which read it the other way.)
- **Coding ASK 7 (an 8-character code).** `diagnoses[].raw` is free text in the stage's input shape, so a long code
  is not an input-shape error (R-1) and must not stop the run. `normalize` returns the canonical text without
  raising; a code outside 3 to 7 characters is billable in no release, so the claim is refused with `COD-2`
  (reason `CODE-010`) and the run carries on.
- **Adjudication ASK 8 (HttpMain arguments).** `HttpMain.main` follows R-1's exit codes like the stage CLIs: an
  unknown flag or a flag with no value is a usage error, exit 2, with the flag named on stderr. One convention for
  every entry point a learner runs.
