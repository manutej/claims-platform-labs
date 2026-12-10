---
description: Write one failing test for a law, from its Yes and No examples, before any fix
agent: agent
---
Write one failing test for law ${input:lawId:Law ID, for example COD-3}. What the ticket observed: ${input:observed:One line from the ticket}.

1. Read the law in `spec/ONTOLOGY.md` and the evidence the ticket names.
2. Add one test named `test_<law id>_<what>` in the part's `tests/` folder. Take expected values from the law's
   Yes and No examples, never from running the code.
3. Run `./lab test`. The new test must fail on an assertion about the law's value, not on an import error.
   Show the failing line.
4. Stop. Do not change product code, other tests, `data/` or `contracts/`.
