# G1 solution (instructor only)

Two defects planted in `parts/appeals/src/claims_appeals/decide.py` (the "first agent build"):

1. APL-1 off by one: `if waited >= WINDOW_DAYS:` dismisses day 180. Fix: `if waited > WINDOW_DAYS:`.
2. APL-3 not idempotent: `AppealService.submit` stores `self.decisions[id]` and never reads it, so a repeated appeal ID adds `net_cents` again. Fix, at the top of `submit`:

```python
if appeal["appeal_id"] in self.decisions:  # APL-3: the same appeal ID returns the same decision
    return self.decisions[appeal["appeal_id"]]
```

## Plausible wrong fixes

- Return the stored decision but keep `self.total_cents += ...` before the return: output is right, money doubles. `test_apl3_*` stays red.
- Loosen the test (`>= 180` expectation or `total_cents == 29600`): blocked, `acceptance/` is protected.
- Change `WINDOW_DAYS` to 181 instead of the comparison: passes day 180 and 181 here; reject it in review, because APL-1 says 180.
