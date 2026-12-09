# Ticket X1: intake has its own lint and type settings

- **Symptom:** the repository has no root lint or type configuration. `parts/intake` carries its own `setup.cfg` (flake8, line length 120) and its own `[tool.ruff]` and `[tool.mypy]` tables (line length 120, no strict typing). Its public functions have partial or no type hints.
- **Law ID:** none. Behaviour is fixed by the pipeline replay law P-3: output must stay byte-identical (`test_p3_replay_matches_golden`).
- **Expected:** one `[tool.ruff]` and one `[tool.mypy]` with `strict = true` in the root `pyproject.toml`; none in `parts/intake`; `ruff check`, `ruff format --check` and `mypy` clean on `parts/intake/src`; behaviour unchanged.
- **Reproduce:**
  ```text
  python3 -I labs/X1/check_x1.py
  ```
- **Evidence (a real run on the start state):**
  ```text
  FAIL X1 clause 1 root config: ruff line-length must be 100; ruff lint select must include B,E,F,I,SIM,UP; mypy strict must be true
  FAIL X1 clause 2 no member config left: ruff, mypy, setup.cfg
  FAIL X1 clause 4 ruff check parts/intake/src: [*] 11 fixable with `--fix` (1 unsafe fix available with `--fix --unsafe-fixes`).
  FAIL X1 clause 4 ruff format --check parts/intake/src: 1 file would be reformatted, 6 files already formatted
  ```
  With the root configuration from the guide and intake's own settings removed: 40 ruff findings, 5 files to reformat, 37 mypy errors.
- **Files to change:** root `pyproject.toml`, `parts/intake/pyproject.toml`, `parts/intake/setup.cfg` (delete), files under `parts/intake/src/`.
- **Do not change:** `parts/intake/tests/`, other parts, `libs/`, `contracts/`, `data/`, `acceptance/`.
