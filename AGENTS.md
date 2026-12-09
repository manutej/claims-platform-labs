# Claims platform: instructions for agents

A small fictional claims pipeline. Stages read and write JSON lines; schemas are in `contracts/`.
Python 3.12 (uv): `parts/intake`, `parts/coding`, `parts/audit`, `libs/contract-py`.
Java 21 (Maven wrapper): `parts/edits`, `parts/adjudication`, `libs/contract-java`.

## Commands (offline; never call pytest, uv or mvn yourself)
- `./lab test` runs every test. It takes a minute or two.
- `./lab check <ID>` is the done-check for a lab, for example `./lab check B3`. It prints PASS or FAIL.
- `./lab run <stage>` runs one stage (intake, coding, edits, adjudication, audit) on stdin.

## Rules
1. Every behaviour is a law with an ID (COD-3, EDT-2, G-1). The laws are in `spec/ONTOLOGY.md`.
   Read the law before you change code. Name its ID in the docstring and in your summary.
2. Fix the function that implements the law. Never special-case a claim ID, a code or a date from a ticket.
3. Do not edit `contracts/`, `data/`, `acceptance/` or an existing test unless the ticket lists that file.
   Add tests. Never weaken, skip or delete one.
4. Do not open the large tables in `data/icd10cm/` or `data/hcpcs/` whole. Search them for one code.
5. Change only the files the ticket names. If you need another file, stop and say why.
6. Money is integer cents (G-2). The date of service decides every table lookup (G-1).
7. If you are not sure, say so. Do not invent a law, a function or a test.
