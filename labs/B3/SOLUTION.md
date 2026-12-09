# B3 solution (instructor only)

Defect: `parts/coding/src/claims_coding/codeset.py`, `is_billable(code, table)` memoises its answer in a module-level dict keyed by
`code` alone (`_ANSWERS`). The first release that sees a code decides the answer for every later release in the same
process. COD-3 requires every cache to be keyed by release. Note: the spec named a `validate._lookup`; on this tree the
only cache is the loader's `@cache` and this memo, both in `codeset.py`, so the files edited are `codeset.py` and one new test file.

## Reference fix (remove the redundant memo; `_billable_codes` is already cached per table file)

```diff
-_ANSWERS: dict[str, bool] = {}
-
-
 def is_billable(code: str, table: Path) -> bool:
 ...
-    if code not in _ANSWERS:
-        _ANSWERS[code] = code in _billable_codes(table)
-    return _ANSWERS[code]
+    return code in _billable_codes(table)
```

An equally valid fix keys the memo by `(code, table)`.

## Reference learner test (`parts/coding/tests/test_release_cache.py`)

```python
from pathlib import Path
from claims_coding.codeset import is_billable

DATA = Path(__file__).resolve().parents[3] / "data" / "icd10cm"


def test_answer_follows_the_release_not_the_first_caller() -> None:
    assert is_billable("M722", DATA / "fy2026.tsv") is True
    assert is_billable("M722", DATA / "fy2027.tsv") is False  # header in FY2027
    assert is_billable("M722", DATA / "fy2026.tsv") is True
```

It fails on the start state (second assert) and passes after the fix.

## Plausible wrong fix

Clearing the cache before each call (`_ANSWERS.clear()`) turns every test green but deletes the cache and hides the cause;
COD-3 asks for a cache keyed by release. The deterministic check cannot tell, so the reviewer must reject it from the diff.
A test that only calls the registry in one order is also a wrong test: it stays green on the defect.
