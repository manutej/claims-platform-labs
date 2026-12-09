# X2: Set your team's standards

**Goal:** give Copilot your team's standards in three small files: (1) the coding rules for your language, (2) a skill for one task you repeat, (3) a hook that runs the tests after every agent edit.

**Time box:** 40 minutes. **Copilot requests:** 3 (one Agent request per step). Every prompt below is exact paste text. The check is deterministic, so you can finish without Copilot (see "If you get stuck").

**Setup:** run `./lab start X2`. It removes both instruction files (`python.instructions.md` and `java.instructions.md`) so you start clean. Open the repository root in VS Code.

**Pick your language once:** Python or Java. The rules are the same; only the file name and the file glob change. Do step 1 for one language. If you do both, the check reads both.

## Steps

1. **Write the team coding standards** (Agent mode, request 1 of 3)
   Look first (2 min, no Copilot): `AGENTS.md` has the commands and the rules (rule 1 is the law-ID rule). `.github/instructions/data.instructions.md` is a finished instruction file; note the front matter between the two `---` lines. `applyTo` says which files the rules cover.

   Python. Paste:
   ```text
   Read AGENTS.md and .github/instructions/data.instructions.md. Create the file .github/instructions/python.instructions.md. It must start with front matter: a line of three dashes, then applyTo: "parts/**/*.py", then a description line, then a closing line of three dashes. After the front matter write at most 6 bullets of Python rules taken only from AGENTS.md: use ./lab test to run tests, name a law ID such as COD-3 in each docstring, full type hints, money is integer cents (G-2), do not edit contracts/ data/ or acceptance/. Do not edit any other file.
   ```
   Java. Paste:
   ```text
   Read AGENTS.md and .github/instructions/data.instructions.md. Create the file .github/instructions/java.instructions.md. It must start with front matter: a line of three dashes, then applyTo: "parts/**/*.java", then a description line, then a closing line of three dashes. After the front matter write at most 6 bullets of Java rules taken only from AGENTS.md: use ./lab test to run tests, name a law ID such as EDT-2 in each Javadoc, money is long cents (G-2) with no floating point, do not edit contracts/ data/ or acceptance/. Do not edit any other file.
   ```
   Then fix by hand anything the check below reports: the file starts with `---` and has an `applyTo:` line; the glob matches real files (`parts/**/*.py` or `parts/**/*.java`; `src/**/*.py` matches nothing); it says `./lab test`; it names a law ID such as COD-3. Python files must not contain `pytest src/`; Java files must not contain a bare `mvn` command.

2. **Turn one repeated task into a skill** (Agent mode, request 2 of 3)
   A skill is a folder with one `SKILL.md` file. A project skill lives in `.github/skills/<name>/SKILL.md`. The `name` in the file must equal the folder name (lowercase letters, numbers, hyphens). Paste:
   ```text
   Create the file .github/skills/run-and-explain-tests/SKILL.md. It must start with front matter: a line of three dashes, then name: run-and-explain-tests, then a description line that says what the skill does and when to use it, then a closing line of three dashes. Below the front matter write 4 short numbered steps: run ./lab test, say so in one line if all pass, otherwise name each failing test with its law ID from spec/ONTOLOGY.md and the file that implements the law, then say in two sentences what the law expects and what the code did. The skill must not edit any file. Do not edit any other file.
   ```

3. **Add a hook that runs the tests after every agent edit** (Agent mode, request 3 of 3)
   A hook is a small JSON file in `.github/hooks/`. The `postToolUse` event fires after a tool finishes, and `matcher` limits it to the edit tools. Paste:
   ```text
   Create the file .github/hooks/test-after-edit.json with exactly this content and nothing else, and do not edit any other file:
   {
     "version": 1,
     "hooks": {
       "postToolUse": [
         {
           "type": "command",
           "matcher": "edit|create",
           "bash": "./lab test",
           "timeoutSec": 300
         }
       ]
     }
   }
   ```
   `./lab test` takes a minute or two, so `timeoutSec` is 300 (the default is 30).

4. **Check**
   ```text
   ./lab check X2
   ```
   Expected: lines starting `ok   X2 clause` (clauses 1 to 4 for each instruction file you wrote, 5 for the skill, 6 for the hook) and `PASS X2 extra check`. The same clauses run alone with `python3 -I labs/X2/check_x2.py`.

## Instructor demo

The check proves the files are shaped correctly. It cannot prove your VS Code runs the hook. The pinned Copilot hooks reference documents `.github/hooks/*.json` for Copilot CLI and the cloud agent; VS Code's own hooks page is not in the pinned docs. The instructor shows live, on the projector, an agent edit followed by the test run. Learners are not blocked on it.

## If you get stuck

- **Copilot is unavailable or the quota is used up.** Type the files yourself. Copy the three starters from `labs/X2/LAB.md` prompts above: the front matter and bullets for step 1 are in the prompt text; the hook JSON is in step 3. Minimum instruction file that passes (Python):
  ```text
  ---
  applyTo: "parts/**/*.py"
  description: "Python rules for intake, coding and audit"
  ---
  - Run tests with `./lab test`.
  - Start every docstring with the law ID, for example `COD-3: ...` (rule 1 in AGENTS.md).
  - New or changed functions have full type hints.
  ```
  Minimum skill:
  ```text
  ---
  name: run-and-explain-tests
  description: Run ./lab test and explain each failure by law ID. Use when asked to run the tests.
  ---
  1. Run `./lab test`.
  2. For each failure name the test and its law ID.
  ```
- **The agent edited other files.** Revert them in the Source Control view and keep only the three new files.
- **No agent mode in your VS Code.** Use Ask mode with the same text and copy the file text from the answer.

## Known failure and fix

- `FAIL X2 clause 1 ... applyTo matches no tracked file`: use `parts/**/*.py` (or `parts/**/*.java`).
- `FAIL X2 clause 3 ... does not contain pytest src/`: delete that text, including a "never run pytest src/" sentence. Say `./lab test` only.
- `FAIL X2 clause 4`: add a law ID such as `COD-3`.
- `FAIL X2 clause 5`: the folder name and `name:` must match, and both `name` and `description` are required.
- `FAIL X2 clause 6`: the file must be valid JSON, sit in `.github/hooks/`, and run `./lab test` under `postToolUse`.
- Copilot copied the whole of `AGENTS.md` into the instruction file. That passes the check, but cut it to your language's rules.

## Early finisher

Add `.github/CODEOWNERS` with one line per rule below, each owner `@claims-platform-leads`: `/parts/audit/`, `/contracts/`, `/libs/`, `/.github/`, `/AGENTS.md`. This is not checked.
