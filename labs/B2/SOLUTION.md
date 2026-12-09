# B2 solution (instructor only)

Defect: in `parts/coding/src/claims_coding/validate.py`, `validate_dx` picks `registry.releases[-1]` (the newest release) instead of
the release in force on the date of service. Every claim is judged against FY2027, so September visits lose codes that
FY2027 made headers (`M722`), and `M7221`/`I4201` are accepted before they existed. It never reads the clock, so
"mock the date" leads nowhere.

## Reference fix

```diff
-    release = registry.releases[-1]
+    release = registry.release_for(dos)
```

## Plausible wrong fix

Choose the release by calendar year (for example `next(r for r in registry.releases if r.id.endswith(dos[:4]))`).
It fixes the ticket's August and May claims but fails the boundary: `M722` on 2026-10-01 is accepted (FY2026 chosen) where
COD-3 requires a refusal. `test_cod3_validity_follows_date_of_service` stays red. Releases take effect on 1 October.
