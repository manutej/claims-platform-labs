# G1: review the first build of the appeals service

**Type:** review and repair (greenfield). **Laws:** APL-1, APL-2, APL-3 (spec/ONTOLOGY.md, APL section); seams S-4, CON-1.

## Situation

`parts/appeals/` was built by a coding agent and merged as it came. Its own tests (`parts/appeals/tests/test_decide.py`, 4 tests) pass.
Lint and `mypy --strict` pass. The acceptance tests in `acceptance/test_appeals.py` were not run before the merge.

## Evidence (real run, start state)

```
FAILED acceptance/test_appeals.py::test_apl1_window_boundary
  AssertionError: day 180 was dismissed, expected it considered
FAILED acceptance/test_appeals.py::test_apl3_overturn_is_idempotent_and_balanced
  AssertionError: total 29600, expected 14800 (APL-3)
2 failed, 2 passed
```

Passing at the same time: `acceptance/test_seams.py::test_s4_every_denial_law_is_classified`, `acceptance/test_contract.py::test_con1_examples_validate_and_round_trip`.

## Required

Find both defects by review against the laws, trace each to its law and example, repair `parts/appeals/src/claims_appeals/decide.py`, and leave tests, contracts and data untouched.
