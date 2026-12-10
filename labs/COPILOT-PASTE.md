# Copilot paste text

The same three helpers that ship as files, as plain text. Use these if a prompt file or the custom agent does not
show up in VS Code, or if you have run out of chat requests. Paste into Copilot Chat, replace the words in
`<angle brackets>`, send.

## 1. explain-law (Ask mode)

```
Explain law <LAW-ID, for example COD-3>.

1. Find the heading "### <LAW-ID>" in spec/ONTOLOGY.md. Quote its Law, Yes and No fields exactly.
   If there is no such heading, say so and stop.
2. Find the function that implements it (its docstring starts with the ID) and the tests that prove it.
3. Answer in this shape and nothing else:
   - Law: the quote, with its file path
   - Enforced in: path::function
   - Proved by: test file and name; list any Yes or No example with no test
   - Check: ./lab test
Do not edit files.
```

## 2. law-test (Agent mode)

```
Write one failing test for law <LAW-ID>. What the ticket observed: <one line from the ticket>.

1. Read the law in spec/ONTOLOGY.md and the evidence the ticket names.
2. Add one test named test_<law id>_<what> in the part's tests/ folder. Take expected values from the law's
   Yes and No examples, never from running the code.
3. Run ./lab test. The new test must fail on an assertion about the law's value, not on an import error.
   Show the failing line.
4. Stop. Do not change product code, other tests, data/ or contracts/.
```

## 3. law-keeper (Ask mode, or choose the law-keeper agent)

Select your change first (open the changed files, or run `git diff` in the terminal and keep it visible), then paste:

```
Review my changes against the laws in spec/ONTOLOGY.md. Read only; do not edit anything.

For each changed function report: the law ID it implements (its docstring); whether the change still satisfies
every Yes and No example of that law; the test that proves it, or "no test".

Also report: any edit under contracts/, data/ or acceptance/, or to an existing test; any claim ID, code or date
copied from a ticket into code; any floating-point money.

Output one table: file, function, law, verdict (holds, breaks, unproven), evidence (path:line).
Do not propose code.
```
