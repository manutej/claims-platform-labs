# B6 solution (instructor only)

Defect (planted in `start.patch`): `duplicate_key()` in `parts/intake/src/claims_intake/dedupe.py` lost the line
`tuple(line["modifiers"]),` from the key tuple. Two lines for the same service on `RT` and `LT` now share a key, so the
higher claim ID is refused with INT-2. The docstring of the function still lists the modifiers.

## Reference fix

```diff
         line["procedure"],
+        tuple(line["modifiers"]),
         line["units"],
```

Observed: INT-2 rejects return from 6 to 2, intake keeps 227 of 236, and all five `lab.json` targets pass.
Modifiers are already sorted by `parse.py` (CON-2), so `tuple(...)` is the sorted tuple.

## Plausible wrong fix

- Adding `claim["billing_npi"]` as well as the modifiers: INT-2 says the billing NPI is not in the key. Observed: all
  acceptance tests and the visible suite stay GREEN with it, so the check does not catch it. The guide tells the learner to
  re-read the law; the early finisher adds a test for it.
- Editing `is_duplicate` or the tests: protected paths, or the INT-2 test, catch this.
