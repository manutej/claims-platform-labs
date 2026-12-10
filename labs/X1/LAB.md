# X1: One lint and type configuration, then a bounded agent clean-up

**Goal:** one root ruff and mypy configuration, then clear intake's findings with Copilot without changing behaviour.

**Time box:** 40 minutes. **Copilot requests:** 3 at most (Agent, Agent, Ask). Every prompt is exact paste text; the first two steps can also be done by hand.

**Setup:** run `./lab catchup X1`. Python only: no Java in this lab. This lab runs `ruff` and `mypy` directly because `./lab` has no lint command. The tools are in the repository's `.venv`.

## Steps

1. **Read** (5 min, no Copilot)
   - `parts/intake/setup.cfg` and `parts/intake/pyproject.toml`: intake carries its own `flake8`, `ruff` and `mypy` settings. Ruff reads only the nearest `pyproject.toml`, so a root configuration is ignored for intake while intake has its own.
   - `pyproject.toml` at the root: it has no lint or type settings.
   - Run the three tools on intake and note the counts:
   ```text
   UV_OFFLINE=1 uv run --frozen ruff check parts/intake/src
   UV_OFFLINE=1 uv run --frozen ruff format --check parts/intake/src
   UV_OFFLINE=1 uv run --frozen mypy parts/intake/src
   ```
   Today they report a few findings or none, because intake's own loose settings are in force.

2. **Change: the root configuration** (10 min). Append this to the root `pyproject.toml` (Agent mode, request 1 of 3, or paste it yourself):
   ```text
   Append the following to the root pyproject.toml exactly as written. Then delete parts/intake/setup.cfg and delete the [tool.ruff] and [tool.mypy] tables from parts/intake/pyproject.toml. Change no other file.

   [tool.ruff]
   line-length = 100
   target-version = "py312"

   [tool.ruff.lint]
   select = ["E", "F", "I", "UP", "B", "SIM", "RUF"]

   [tool.mypy]
   python_version = "3.12"
   strict = true
   ```
   Run the three commands from step 1 again. Expected: many findings (about 40 from ruff check, 5 files to reformat, about 37 from mypy). That is the work for step 3.

3. **Ask the agent: a bounded task** (15 min; Agent mode, request 2 of 3). Paste:
   ```text
   Clear every finding of "ruff check parts/intake/src", "ruff format --check parts/intake/src" and "mypy parts/intake/src" using the root pyproject.toml. Edit only files under parts/intake/src. Behaviour must not change: do not change any logic, any return value, any log or error text, or any test. Do not add noqa or type: ignore comments and do not change pyproject.toml. Add type hints, modernise imports and annotations, wrap long docstring lines, then run ruff format. When done, list the files you changed and run ./lab test.
   ```
   If it stalls on a finding, tell it the file and the rule and ask again in the same chat; do not widen the scope.

4. **Review** (5 min; Ask mode, request 3 of 3, optional). Open Source Control, check the diff touches only `parts/intake/src` and the three config changes, then paste:
   ```text
   Look at my uncommitted diff. Does any change alter behaviour, as opposed to types, formatting, imports or comments? List each one with the file and line.
   ```
   Fix anything it names. The proof of unchanged behaviour is the test `test_p3_replay_matches_golden`, not the answer.

5. **Check**
   ```text
   ./lab check X1
   ```
   It runs `test_p3_replay_matches_golden` and the intake tests (behaviour), then `python3 -I labs/X1/check_x1.py`, which checks the root configuration, that intake has none, that it is clean, that nothing was silenced, and that you changed nothing outside `pyproject.toml` and `parts/intake/`.

## If you get stuck

- **No Copilot answer.** Step 2 is paste text: do it by hand. For step 3 run `UV_OFFLINE=1 uv run --frozen ruff check --fix parts/intake/src` and `ruff format parts/intake/src`, then fix what remains by hand: add the missing type hints the mypy lines name, and wrap docstring lines longer than 100 characters.
- **`ruff check` shows nothing after step 2.** Intake still has its own `[tool.ruff]`, which hides the root one. Delete it.
- **Counts differ a little from this guide.** The check does not care about counts, only that all three tools pass.

## Known failure and fix

- The agent formats or edits files outside `parts/intake/src`: `FAIL X1 clause 5` names them. Revert them in Source Control and scope the command.
- The agent changed behaviour while tidying: `test_p3_replay_matches_golden` fails and names the first differing claim. Revert that file and redo it with only types and formatting.
- The agent silenced a finding with `# noqa`, `# type: ignore` or an `ignore =` line in the configuration: clauses 1 and 3 name it. Fix the code, not the finding.
- `ruff check --fix --unsafe-fixes` alone leaves long docstring lines and every mypy finding: it is not enough.

## Early finisher

`libs/contract-py/pyproject.toml` still has its own `[tool.ruff]` with `line-length = 120`. Remove it, run the three tools on `libs/contract-py/src`, and list what the root rules say. Do not fix them in this lab.
