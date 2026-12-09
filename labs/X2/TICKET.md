# Ticket X2: Python files have no path-specific instructions

- **Symptom:** the repository has path-specific instruction files for Java (`java.instructions.md`) and data (`data.instructions.md`), but none for Python. Copilot working in `parts/` gets only the repository-wide file.
- **Law ID:** none applies. Rule 1 of `AGENTS.md` (cite a law ID, for example COD-3) is the rule the new file must carry.
- **Expected:** `.github/instructions/python.instructions.md` exists, applies to the Python files under `parts/`, says to run tests with `./lab test`, and names a law ID.
- **Reproduce:**
  ```text
  python3 -I labs/X2/check_x2.py
  ```
- **Evidence (a real run on the start state):**
  ```text
  FAIL X2  .github/instructions/python.instructions.md does not exist (create it; see labs/X2/LAB.md steps 3 and 4)
  ```
- **Files to change:** `.github/instructions/python.instructions.md` only.
- **Do not change:** `AGENTS.md`, `.github/copilot-instructions.md`, the other instruction files, `contracts/`, `data/`, `acceptance/`, tests.
