# B10 solution (instructor only)

Defect (planted in `start.patch`): `MueEdit.unitsToJudge` in `parts/edits/src/main/java/lab/claims/edits/MueEdit.java`
returns `line.units()` for every line; the grouping by code and date of service for indicators 2 and 3 is gone, so split
claims are never summed. The javadoc above the method still describes the law (the change left it untouched).

## Reference fix

```diff
-        return line.units();
+        if (!table.sumsAcrossLines(line.procedure())) {
+            return line.units();
+        }
+        return claim.stream()
+                .filter(l -> l.procedure().equals(line.procedure()) && l.dos().equals(line.dos()))
+                .mapToLong(Line::units)
+                .sum();
```

Observed: red on the start state (3 tests in `Edt3MueTest`, `test_p2_control_totals`, `test_p3_replay_matches_golden`);
green after the reverse patch. `test_aud1_seeded_fires_twin_does_not` stayed green in the run (MUTATIONS.md expected it red).

## Plausible wrong fixes (not run)

- Summing over the whole claim without the date filter: `sameCodeOnDifferentDatesIsNotSummed` goes red.
- Summing only when indicator is 3: `indicatorTwoSumsLikeIndicatorThree` goes red.
- Capturing the 4+4+4 claim IDs in code: the ticket numbers do not belong in code; `law-keeper` is told to flag it.
