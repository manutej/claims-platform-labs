# B11 solution (instructor only)

Defect (planted in `start.patch`): `TimelyFiling.check` in `parts/adjudication/src/main/java/lab/claims/adjudication/TimelyFiling.java`
computes `late` as `!received.isBefore(lastTimelyDay)`, so the anniversary day itself is late. ADJ-1: timely when `received <= DOS + 1 year`.

## Reference fix

```diff
-        boolean late = !LocalDate.parse(receivedDate).isBefore(lastTimelyDay);
+        boolean late = LocalDate.parse(receivedDate).isAfter(lastTimelyDay);
```

Observed: red on the start state (`Adj1TimelyFilingTest...:27`, `test_p2_control_totals`, `test_p3_replay_matches_golden`); green after the reverse patch.

## Plausible wrong fix (run)

`late = ChronoUnit.DAYS.between(dos, received) > 365` fixes the ticket's three claims but stays red:
`Adj1TimelyFilingTest...:37 ADJ-1 Yes: DOS 2027-03-10 received 2028-03-10 is timely across 29 February`.
