---
name: run-and-explain-tests
description: Run the whole test suite and explain each failure in plain English with its law ID. Use when asked to run the tests, check my work or find out why a test fails.
---
# Run the tests and explain the result

1. Run `./lab test`. Never call pytest, uv or mvn yourself.
2. If everything passes, say so in one line.
3. If a test fails, name the test, the law ID it checks (for example COD-3, see `spec/ONTOLOGY.md`) and the file that implements that law.
4. Say what the law expects and what the code did instead, in two sentences. Do not edit any file.
