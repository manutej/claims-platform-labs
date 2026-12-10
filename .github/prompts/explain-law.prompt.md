---
description: Explain one law by its ID and show where it is enforced and tested
agent: ask
---
Explain law ${input:lawId:Law ID, for example COD-3}.

1. Find the heading `### ${input:lawId}` in `spec/ONTOLOGY.md`. Quote its Law, Yes and No fields exactly.
   If there is no such heading, say so and stop.
2. Find the function that implements it (its docstring starts with the ID) and the tests that prove it.
3. Answer in this shape and nothing else:
   - Law: the quote, with its file path
   - Enforced in: `path::function`
   - Proved by: test file and name; list any Yes or No example with no test
   - Check: `./lab test`
Do not edit files.
