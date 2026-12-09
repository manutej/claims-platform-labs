# B11: Last-day claims denied

**Goal**: debug and fix a one-line off-by-one in the timely-filing check, with an agent, and review its change.
**Time box**: 20 minutes. **Copilot requests**: at most 3 (every prompt below is also exact paste text; the lab is finishable without Copilot answering).
**Law**: ADJ-1 in [`spec/ONTOLOGY.md`](../../spec/ONTOLOGY.md), section "ADJ-1". **Language**: Java 21.

## 0. Set up (no Copilot)

1. Open a terminal in the repository root. Make sure `./lab test` is green on a clean tree (about 2 minutes).
2. Plant the defect. Do not open `labs/B11/start.patch`; it contains the answer.

```sh
./lab start B11
```

## 1. Read

1. Read [`TICKET.md`](TICKET.md).
2. See the failing test:

```sh
./mvnw -o -q -pl :adjudication -am -Dtest=Adj1TimelyFilingTest -Dsurefire.failIfNoSpecifiedTests=false test
```

The failure starts `Adj1TimelyFilingTest.anniversaryDayIsTimelyNextDayIsLate:27 ADJ-1 Yes: received on the anniversary ...`.

## 2. Ask (Copilot, Ask mode, request 1 of 3)

Attach `spec/ONTOLOGY.md` (`#file:spec/ONTOLOGY.md`) and paste:

```text
In #file:spec/ONTOLOGY.md read the section ADJ-1. In three sentences: on which day is a line still timely, and what happens with a date of service of 29 February? Then say whether DOS 2025-11-03 received 2026-11-03 is timely, and DOS 2027-03-10 received 2028-03-10. Quote the law lines you used.
```

## 3. Debug and fix (Copilot, Agent mode, request 2 of 3)

1. Switch to **Agent** mode and paste:

```text
The test Adj1TimelyFilingTest.anniversaryDayIsTimelyNextDayIsLate in parts/adjudication fails: a line received on the anniversary of the date of service is denied PLAN-129 but law ADJ-1 in spec/ONTOLOGY.md says it is timely. Find the cause in parts/adjudication/src/main/java/lab/claims/adjudication/TimelyFiling.java and fix it. Keep using calendar arithmetic (plusYears), do not count days. Change only that file. Do not edit tests.
```

2. Read what the agent changed: `git diff`. It must touch only `TimelyFiling.java`.
3. No Copilot? In `check`, the late test is one comparison against `lastTimelyDay`. The law says timely when `received <= lastTimelyDay`, so late is `received` strictly after it.

## 4. Review (Copilot, Ask mode, request 3 of 3, optional)

```text
Review my diff (git diff) against law ADJ-1 in spec/ONTOLOGY.md. Does it still treat 29 February plus one year as 28 February, and a window across 29 February 2028 (366 days) as timely? Read only; do not edit.
```

## 5. Check

```sh
./lab check B11
```

Expected: `PASS B11`. Then run `./lab test` once.

## If you get stuck

- Still red: `git diff`. The comparison must be "late only when received is after `lastTimelyDay`".
- Lost your place: `git checkout -- .` puts the tree back to the planted start state.
- Out of Copilot requests: steps 2 to 4 are optional; the one changed line is in `TimelyFiling.check`.

## Known failure and fix

An agent may replace the comparison with `ChronoUnit.DAYS.between(dos, received) > 365`. It looks right for the ticket's three claims but denies DOS 2027-03-10 received 2028-03-10 (366 days across 29 February 2028, timely by law), so `Adj1TimelyFilingTest` stays red at the leap-day assertion. Undo and keep `plusYears`.
Editing the test fails the protected-path check.

## Early finisher

Add one visible case in a new test file for DOS 2028-02-29 received 2029-02-28 (timely) and 2029-03-01 (late), copied from the ADJ-1 **Law** text, and run it on the start state first.
