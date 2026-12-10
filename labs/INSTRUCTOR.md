# Instructor notes: building the learner copy

This repo is the instructor version (answers included). Learners get a copy without answers.

## Build

Commit first: the export reads `git archive HEAD`, so uncommitted work is not included.

    sh tools/export-learner.sh /path/to/empty-dir

The script extracts this folder from HEAD, removes the items below, patches `./lab solution <ID>` to print
"Solutions are with your instructor.", runs `git init` with one commit ("Claims platform labs"), lists what it
removed, then scans the copy. It exits 1 if a marker remains: files named SOLUTION*, MUTATIONS*, RED-RUN* or
GREEN-RUN*, or the text "reference fix" under `labs/`.

## Removed, and why

- `labs/*/SOLUTION.md`, `SOLUTION.diff`, `labs/*/reference/`, `labs/_reference/`: the answers.
- `spec/MUTATIONS.md`: the planted faults behind the labs.
- `spec/*REVIEW*.md`, `spec/DATA-FIX-W3.md`, `spec/WAVE*-RULINGS.md`, `VERIFIED.md`: review and verification records that describe findings and fixes.
- `RED-RUN*` and `GREEN-RUN*` records anywhere (acceptance/, parts/*/, tests/data/): they show failing output and the fixes that turn it green.
- `tools/mutation*`, `tools/export-learner.sh`, `labs/INSTRUCTOR.md`: instructor tooling.

Kept on purpose: `labs/G1/law-keeper-run.md` (catch-up aid) and all tests (learners need them to run `./lab check`).
