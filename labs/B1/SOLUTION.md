# B1 solution (instructor only)

Defect (planted in `start.patch`): `normalize()` in `parts/coding/src/claims_coding/normalize.py` ends with `[:6]`, so the
7th character is cut: `S72.001A` becomes `S72001`, a header code that is billable in no release, so COD-2 rejects it.
COD-1 says "never shortens". The reject names COD-2 (downstream), the cause is COD-1 (one function upstream).

## Reference fix

```diff
-    return raw.strip().upper().replace(".", "", 1)[:6]
+    return raw.strip().upper().replace(".", "", 1)
```

Observed: after the fix COD-2 rejects return to 3 and all four `lab.json` targets pass.

## Plausible wrong fixes

- `[:7]`: passes the COD-1 test and the ticket's examples, but still truncates longer text, so an 8-character code
  (`S72001AB`) is accepted. `test_malformed_code_is_refused_and_later_claims_are_still_coded` stays red; that is why it is
  in `lab.json`.
- Editing `validate.py` or the test to accept `S72001`: protected paths and the COD-2 test catch this.
- Editing `acceptance/test_coding.py`: protected.
