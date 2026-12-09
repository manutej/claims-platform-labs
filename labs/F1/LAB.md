# F1: Support the FY2027 ICD-10-CM release

**Goal:** add the FY2027 release to the coding stage without changing any claim dated before 2026-10-01.
**Time box:** 60 minutes. **Copilot requests:** at most 3 (plan, implement, one review). Completions are free.
**Done when:** `./lab check F1` prints `PASS F1`.

Laws: COD-3 (a code's validity follows the release in force on the date of service), COD-2, G-1 (no clock reads). Text: `spec/ONTOLOGY.md`, COD section.

## 0. Start

```
./lab start F1
```

Open `labs/F1/TICKET.md`. Keep it open.

## 1. Read (5 min, no Copilot)

1. Open `data/icd10cm/releases.json`. One row.
2. Open `parts/coding/src/claims_coding/codeset.py` (loads one table), `validate.py` (takes a path, not a registry), `cli.py` (`RELEASE_ID` is a constant).
3. Run the red check and read the first failure:
   ```
   ./lab check F1
   ```
   Expected first failure: `claims_coding.codeset.load_registry does not exist yet`.

## 2. Ask: plan (Copilot request 1, mode: Agent, plan only)

4. Paste this into Copilot Chat in Agent mode. It asks for a plan and no edits.

   ```
   Read labs/F1/TICKET.md and spec/ONTOLOGY.md (COD-3). Do not edit any file yet.
   Plan the change in at most 6 steps. Name every file you will edit (I expect
   data/icd10cm/releases.json, parts/coding/src/claims_coding/codeset.py, validate.py and cli.py).
   Releases must be rows in releases.json, not dates in code. Say what you will NOT touch.
   ```

5. Check the plan before you accept it:
   - It lists at most 4 files and none under `data/expected/`, `acceptance/` or `tests/`.
   - It does not contain the literal `2026-10-01` in Python code.
   - If it does either, reply: `Revise the plan: releases are data rows, and protected paths are read-only.`

No Copilot, or no quota? Use this plan: (a) add a row; (b) add `Release`, `CodeSetRegistry.release_for`, `load_registry` to `codeset.py`; (c) `validate_dx(code, dos, registry)`; (d) `cli.py` loads the registry and writes `release.id`.

## 3. Change (Copilot request 2, mode: Agent)

6. Paste:

   ```
   Implement the plan. Edit only data/icd10cm/releases.json and the files under
   parts/coding/src/claims_coding/. Add to codeset.py: a frozen dataclass Release(id, effective, table),
   a frozen dataclass CodeSetRegistry(releases) with release_for(dos) -> Release | None, and
   load_registry(reference: Path) -> CodeSetRegistry reading icd10cm/releases.json (sorted by effective date).
   validate_dx(code, dos, registry) returns "COD-3" when no release is in force on dos or when the code is
   billable in another release, "COD-2" when billable in none, else None. In cli.py use the registry and write
   release.id into coding.release_id. Use the earliest line date of service. Add docstrings that cite the law ID.
   Do not touch data/expected, acceptance or tests. Then run: ./lab check F1
   ```

7. Without Copilot: write the four edits by hand, using the plan in step 5. Completions help with the dataclasses.
8. Add the second row to `releases.json` yourself if the agent did not.

## 4. Check

9. ```
   ./lab check F1
   ```
   `PASS F1` means: the coding acceptance tests pass, the pipeline golden replays, protected paths are untouched, and claims dated before 2026-10-01 are unchanged (`acceptance/test_f1_old_claims.py`).
10. Read your diff: `git diff --stat`. Four files or fewer.

## If you get stuck

- `load_registry does not exist yet`: step 3 is not done; the name and module are fixed by the tests.
- One claim differs (`claim CLM-... dated before 2026-10-01 changed`): the release for that claim moved. Use the **earliest line** date of service, and use the release in force, not the latest release.
- `protected path changed: data/expected/...`: the agent regenerated the golden to get green. Undo it: `git checkout HEAD -- data/expected`, then fix the code.
- `releases.json` is read from `--reference data`, folder `icd10cm`, next to the tables.

## Known failure and fix

Copilot often writes `if dos >= "2026-10-01"` in Python and leaves `releases.json` at one row. Tests with a different release row (`test_cod3_validity_follows_date_of_service`) stay red. Fix: the date lives only in `releases.json`; `release_for` compares the date of service with each row's `effective`.

## Early finisher

Add a test in `parts/coding/tests/` that a missing or malformed `releases.json` makes `claims-coding` exit 1 with a message on stderr, not a traceback. (It is not part of the check.)
