# B4 solution (instructor only)

Defect: `_billable_codes` in `parts/coding/src/claims_coding/codeset.py` lost its `if row["billable"] == "1"` clause, so header rows (flag 0)
count as billable. `start.patch` also adds the weak test `parts/coding/tests/test_codeset.py::test_loads_release`, which asserts two
billable codes and one absent code and so passes with and without the defect.

## Reference fix

```diff
-        return frozenset(row["code"] for row in rows)
+        return frozenset(row["code"] for row in rows if row["billable"] == "1")
```

(and restore the docstring line "Returns the codes whose ``billable`` flag is 1.")

## Reference stronger test (add to `parts/coding/tests/test_codeset.py`)

```python
def test_header_codes_are_not_billable() -> None:
    for code in ("S72001", "T360X1", "A00"):  # flag 0 in the FY2026 table (COD-2 No examples)
        assert not is_billable(code, FY2026)
```

It fails on the start state and passes after the fix. A good strengthening also pins a code that is a header in one release and billable in another
(`M722` in `fy2027.tsv` is a header).

## Plausible wrong fixes

- Filtering by code length (`len(code) == 7`): passes the three header examples for some codes but breaks 3 to 6 character billable codes
  (`E1165`); `test_cod2_header_codes_are_not_billable` and the pipeline tests catch it.
- A strengthened test that only repeats the three codes from the ticket and no `M722`: acceptable for the check, weaker as a regression net.
