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
