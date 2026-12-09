# Ticket X2: Set your team's standards

- **Symptom:** the repository has path-specific instructions only for data. Copilot working in `parts/` gets no language rules, has no skill for running and explaining the tests, and nothing runs the tests after an agent edit.
- **Law ID:** none applies. Rule 1 of `AGENTS.md` (cite a law ID, for example COD-3) is the rule the new instruction file must carry.
- **Expected:**
  1. `.github/instructions/python.instructions.md` or `.github/instructions/java.instructions.md` (your choice) exists, applies to your language's files under `parts/`, says to run tests with `./lab test`, and names a law ID.
  2. `.github/skills/<name>/SKILL.md` exists with `name` (equal to the folder name) and `description` front matter.
  3. A file in `.github/hooks/` runs `./lab test` on the `postToolUse` event.
- **Reproduce:**
  ```text
  python3 -I labs/X2/check_x2.py
  ```
- **Evidence (a real run on the start state):**
  ```text
  FAIL X2 clause 1 instructions: write .github/instructions/python.instructions.md or java.instructions.md
  FAIL X2 clause 5 skill: no folder under .github/skills/ (make .github/skills/<name>/SKILL.md)
  FAIL X2 clause 6 hook: no .github/hooks/*.json file
  FAIL X2 extra check
  ```
- **Files to change:** one instruction file, one `SKILL.md`, one hook JSON file. Nothing else.
- **Do not change:** `AGENTS.md`, `.github/copilot-instructions.md`, `data.instructions.md`, `contracts/`, `data/`, `acceptance/`, tests.
