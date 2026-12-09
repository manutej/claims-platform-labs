# X2 solution (instructor only)

Reference fix: create `.github/instructions/python.instructions.md` with this content (the same file as `labs/_reference/python.instructions.md`; it is the file `start.patch` deletes, so `git apply -R labs/X2/start.patch` restores it):

```text
---
applyTo: "parts/**/*.py"
description: "Python rules for intake, coding and audit"
---
- Python 3.12. New or changed functions have full type hints.
- One small pure function per law. Its docstring starts `<LAW-ID>: <the law in one sentence>`.
- Records are the models in `claims_contract`. Do not pass raw dicts between functions.
- Tests are pytest, in `parts/<part>/tests/`, named `test_<law id>_<what>`.
  Expected values come from the law's Yes and No examples in `spec/ONTOLOGY.md`, never from running the code.
- Run tests with `./lab test`. Do not fix lint or type findings outside the function you are changing.
```

Law-ID clause: the check accepts a concrete ID (`COD-3`) or the placeholder `LAW-ID`, because the reference file uses the placeholder.

Plausible wrong fixes (each fails the check, with the line shown):
- `applyTo: "src/**/*.py"` (no such path): clause 1 prints the dead glob.
- Copying the stale habit `pytest src/` into the file, even inside a prohibition: clause 3.
- Front matter missing its opening `---` (Copilot sometimes writes a code fence around the file): clause 1.
- A tidy file with no law ID: clause 4.

Not graded: prose quality, length, whether Copilot or the learner wrote it.
