# X1 solution (instructor only)

Reference: `SOLUTION.diff` (apply on the start state with `git apply labs/X1/SOLUTION.diff`). It has four parts:

1. Root `pyproject.toml` gains the configuration printed in LAB.md step 2.
2. `parts/intake/setup.cfg` is deleted and the `[tool.ruff]` and `[tool.mypy]` tables leave `parts/intake/pyproject.toml`.
3. Type hints on every intake function, built-in generics (`dict`, `list`, `set`, `tuple`), `X | None`, sorted imports, unused `os` import removed, `sorted([...])` back to the generator form, the redundant `open(..., "r")` back to `path.open`, and the if/else-return-bool in `check_npi` back to one `return`.
4. `ruff format` plus wrapped docstrings (12 lines over 100 characters; the formatter does not wrap docstrings).

Verified on a copy: `check_x1.py` red on the start state (clauses 1, 2, 4), green after the diff; `test_p3_replay_matches_golden` and `parts/intake` pass; `./lab test` rc 0.

Plausible wrong fixes, all red:
- `ruff check --fix --unsafe-fixes` and `ruff format` only: 12 ruff findings (long docstrings) and 38 mypy errors remain (clause 4).
- `ignore = ["E501"]` in the ruff table: clause 1 names `ignore`.
- `# noqa` or `# type: ignore` comments: clause 3.
- Keeping intake's own `[tool.ruff]`: the root rules are never applied to intake; clause 2.
- Editing `parts/intake/tests/` to quiet findings: clause 5.

Behaviour guard: `test_p3_replay_matches_golden` stays green on the start state and must stay green; it does not turn red on the start state. The check script is what is red there.
