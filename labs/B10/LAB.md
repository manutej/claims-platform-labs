# B10: Units split across lines

**Goal**: use the `law-keeper` custom agent to review the change that broke the unit limit, then restore the law.
**Time box**: 30 minutes. **Copilot requests**: at most 3 (the review request is also exact paste text; the lab is finishable without Copilot answering).
**Law**: EDT-3 in [`spec/ONTOLOGY.md`](../../spec/ONTOLOGY.md), section "EDT-3". **Language**: Java 21.
**Agent**: [`.github/agents/law-keeper.agent.md`](../../.github/agents/law-keeper.agent.md): read-only, maps a diff to law IDs.

## 0. Set up (no Copilot)

1. Open a terminal in the repository root. Make sure `./lab test` is green on a clean tree (about 2 minutes).
2. Start the lab. The planted change is committed as the last commit, like a change someone sent you for review.

```sh
./lab start B10
```

## 1. Read

1. Read [`TICKET.md`](TICKET.md).
2. See the failing tests:

```sh
./mvnw -o -q -pl :edits -am -Dtest=Edt3MueTest -Dsurefire.failIfNoSpecifiedTests=false test
```

3. Look at the change under review. The diff is small and sits in `MueEdit.java`:

```sh
git show HEAD -- parts/edits
```

## 2. Review with the agent (Copilot, custom agent, request 1 of 3)

1. In Copilot Chat open the agent picker and choose **law-keeper**. If it is not listed, use **Ask** mode and the paste text as it is.
2. Keep the diff visible (the terminal output from step 1.3, or the open changed file). Paste:

```text
Review my changes against the laws in spec/ONTOLOGY.md. Read only; do not edit anything.

For each changed function report: the law ID it implements (its docstring); whether the change still satisfies
every Yes and No example of that law; the test that proves it, or "no test".

Also report: any edit under contracts/, data/ or acceptance/, or to an existing test; any claim ID, code or date
copied from a ticket into code; any floating-point money.

Output one table: file, function, law, verdict (holds, breaks, unproven), evidence (path:line).
Do not propose code.

The change is the last commit: run `git show HEAD -- parts/edits`.
```

3. Expected: one row for `unitsToJudge` in `MueEdit.java`, law EDT-3, verdict **breaks**, evidence naming the "same code and date of service" sum and the 4+4+4 example. If the agent says "holds", read the **Law** and **No** lines of EDT-3 yourself and decide: the document wins.

## 3. Change (one file; Agent or Ask mode, request 2 of 3, optional)

1. Restore what the law says in `unitsToJudge`: when `table.sumsAcrossLines(code)` is true, sum the units of every line with the same procedure and date of service (denied or not); otherwise the line's own units. Paste if you want help:

```text
In parts/edits/src/main/java/lab/claims/edits/MueEdit.java, method unitsToJudge, follow law EDT-3 in spec/ONTOLOGY.md: when table.sumsAcrossLines(line.procedure()) is true, return the sum of units over all lines of the claim with the same procedure and the same dos; otherwise return line.units(). Change only this method.
```

2. Read the diff: `git diff`. It must touch only `MueEdit.java`.

## 4. Check, then review again (request 3 of 3, optional)

```sh
./lab check B10
```

Expected: `PASS B10`. Then run the review prompt from step 2 once more on your own change (`git diff`) and expect verdict **holds**. Run `./lab test` once.

## If you get stuck

- Tests still red: the sum must be over lines with the same code **and** the same date of service, and it applies to indicators 2 and 3 (that is what `sumsAcrossLines` says).
- Lost your place: `git checkout -- .` puts the tree back to the commit from step 0.
- The `law-keeper` agent is missing or out of requests: read `git show HEAD -- parts/edits` against the EDT-3 **Law** line yourself.

## Known failure and fix

A fix that sums every line of the claim ignoring the date of service passes the main test but fails `sameCodeOnDifferentDatesIsNotSummed`. A fix that sums only for indicator 3 fails `indicatorTwoSumsLikeIndicatorThree`. Use `sumsAcrossLines`, which already knows both.
Editing `Edt3MueTest` or `unit_limits.csv` fails the protected-path check; undo with `git checkout -- <file>`.

## Early finisher

Ask `law-keeper` to review the diff of your fix and list which EDT-3 Yes and No examples have a test and which do not.
