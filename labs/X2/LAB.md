# X2: Write the missing Python instructions file

**Goal:** add `.github/instructions/python.instructions.md`, drafted by Copilot from `AGENTS.md`, so Copilot follows Python rules whenever you work in `parts/`.

**Time box:** 40 minutes. **Copilot requests:** 3 at most (Ask, Agent, Ask). Every prompt below is exact paste text. The check is deterministic, so you can finish without Copilot (see "If you get stuck").

**Setup:** run `./lab catchup X2` (it removes `python.instructions.md`). Open the repository root in VS Code.

## Steps

1. **Read** (5 min, no Copilot)
   - `AGENTS.md`: the commands and the rules. Rule 1 is the law-ID rule.
   - `.github/instructions/java.instructions.md`: a finished path-specific file. Note the front matter between the two `---` lines. `applyTo` is a glob; the file applies only to files that match it.
   - `.github/copilot-instructions.md`: the repository-wide file.
   - Laws are listed in `spec/ONTOLOGY.md` (for example COD-3).

2. **Ask** (request 1 of 3, Ask mode; ungraded "before" probe)
   Open `parts/coding/src/claims_coding/validate.py` (or any `.py` file under `parts/coding/src/`). Paste:
   ```text
   I am in a Python file of this repository. How do I run its tests, and what must a new Python function look like here? Name the instruction files you used.
   ```
   Open the **References** list under the answer, if your version shows one. Note which instruction files are listed. Copilot should not list a Python file, because none exists yet. The answer varies from run to run; nothing here is graded.

3. **Agent** (request 2 of 3, Agent mode)
   Paste:
   ```text
   Read AGENTS.md and .github/instructions/java.instructions.md. Create the file .github/instructions/python.instructions.md. It must start with front matter: a line of three dashes, then applyTo: "parts/**/*.py", then a description line, then a closing line of three dashes. After the front matter write at most 6 bullets of Python rules taken only from AGENTS.md: use ./lab test to run tests, name a law ID such as COD-3 in each docstring, full type hints, money is integer cents (G-2), do not edit contracts/ data/ or acceptance/. Do not edit any other file.
   ```
   Keep the file the agent writes (or copy its text into the file yourself). Do not accept edits to other files.

4. **Change** (10 min, by hand)
   Open `.github/instructions/python.instructions.md` and make sure it has all four of these. Fix the file yourself where Copilot missed one:
   1. The file starts with `---`, has an `applyTo:` line, and ends the front matter with `---`.
   2. The `applyTo` glob matches real files. `parts/**/*.py` does; a glob such as `src/**/*.py` matches nothing.
   3. It tells the reader to run tests with `./lab test`.
   4. It names a law ID (for example COD-3).
   It must not contain the old command `pytest src/`, not even in a sentence that forbids it.

5. **Ask** (request 3 of 3, optional, Ask mode)
   Open the same Python file as in step 2 and paste:
   ```text
   I am in a Python file of this repository. How do I run its tests, and what must a new Python function look like here? Name the instruction files you used.
   ```
   `python.instructions.md` should now appear in the References list, where your version shows one. Skip this step if your request quota is used up.

6. **Check**
   ```text
   ./lab check X2
   ```
   Expected: the four lines `ok   X2 clause ...` and `PASS X2 extra check`. The same four clauses run alone with `python3 -I labs/X2/check_x2.py`.

## If you get stuck

- **Copilot is unavailable or the quota is used up.** Type the file yourself. Minimum that passes:
  ```text
  ---
  applyTo: "parts/**/*.py"
  description: "Python rules for intake, coding and audit"
  ---
  - Run tests with `./lab test`.
  - Start every docstring with the law ID, for example `COD-3: ...` (rule 1 in AGENTS.md).
  - New or changed functions have full type hints.
  ```
- **The agent edited other files.** Revert them in the Source Control view and keep only `python.instructions.md`.
- **No agent mode in your VS Code.** Use Ask mode with the step 3 text and copy the file text from the answer.

## Known failure and fix

- `FAIL X2 clause 1 applyTo matches no tracked file: <glob>`: the glob matches nothing in the repository. Use `parts/**/*.py`.
- `FAIL X2 clause 3 does not contain pytest src/`: delete that text, including a "never run pytest src/" sentence. Say `./lab test` only.
- `FAIL X2 clause 4`: add a law ID such as `COD-3`.
- Copilot copied the whole of `AGENTS.md` into the file. That passes the check, but cut it to the Python rules; the repository file already holds the rest.

## Early finisher

Add `.github/CODEOWNERS` with one line per rule below, each owner `@claims-platform-leads`: `/parts/audit/`, `/contracts/`, `/libs/`, `/.github/`, `/AGENTS.md`. This is not checked.
