# test_lab.sh: red then green (2026-12-09)

Command: `sh tests/lab/test_lab.sh` from the repository root. 16 assertions, one or more per subcommand.
`LAB_DRY_RUN=1` makes `lab` print its commands, so the assertions need no network and take under a second.
`doctor-ok` needs `./lab setup` to have run (it checks `.venv`).

## Red (before `lab` existed)

Counts: passed=0 failed=16. Reason: `./lab` does not exist (exit 127 on every assertion); the file was not yet written.

```
FAIL usage-no-args (exit 127, want 0; want text: usage: lab)
     | env: './lab': No such file or directory
FAIL unknown-subcommand (exit 127, want 2; want text: unknown command: nope)
     | tests/lab/test_lab.sh: 11: ./lab: not found
... (all 16 the same: exit 127, ./lab not found)
passed=0 failed=16
```

## First green attempt (after `lab` written)

passed=14 failed=2, both genuine:
- `doctor-ok`: `.venv` missing because `./lab setup` had not run. Fixed by running setup, not by changing the test.
- `check-unknown-id`: expected `known IDs: B1`, `lab` listed `S0` first. Fixed in `lab` (list order), test unchanged.

## Green

Counts: passed=16 failed=0 (test file byte-identical to the red run).

```
ok   usage-no-args ... ok   budget-delegates
---
passed=16 failed=0
```
