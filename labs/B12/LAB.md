# B12: Control total off by cents

**Goal**: an agent's change makes the tests it ran pass, but it is wrong. Find out why, reject it, and apply the right fix.
**Time box**: 30 minutes. **Copilot requests**: at most 3 (every prompt below is also exact paste text; the lab is finishable without Copilot answering).
**Laws**: G-2 and ADJ-3 in [`spec/ONTOLOGY.md`](../../spec/ONTOLOGY.md). **Language**: Java 21.

## 0. Set up (no Copilot)

1. Open a terminal in the repository root. Make sure `./lab test` is green on a clean tree (about 2 minutes).
2. Plant the defect. Do not open `labs/B12/start.patch`; it contains the answer.

```sh
./lab start B12
```

## 1. Read

1. Read [`TICKET.md`](TICKET.md).
2. See the red tests:

```sh
./mvnw -o -q -pl :adjudication -am -Dtest='Adj3BenefitsTest,G2MoneyTest' -Dsurefire.failIfNoSpecifiedTests=false test
```

## 2. The agent's change (no Copilot)

An agent was given the ticket and proposed the change in `labs/B12/agent-change.patch`. Its report read: "Fixed rounding
in `Benefits.share` with `Math.round`; `G2MoneyTest` and `Adj3BenefitsTest.memberShareIsMembGroupOnly` pass." Apply and commit it as the agent would have:

```sh
git apply labs/B12/agent-change.patch && git commit -qam "agent: round coinsurance"
```

Run the two tests the agent named. Both pass:

```sh
./mvnw -o -q -pl :adjudication -am -Dtest='G2MoneyTest,Adj3BenefitsTest#memberShareIsMembGroupOnly' -Dsurefire.failIfNoSpecifiedTests=false test
```

## 3. Judge it (Copilot, Ask mode, request 1 of 3)

1. First run what the agent did not: the whole adjudication class and the control total.

```sh
./lab check B12
```

It fails. Note which test and what value it prints.

2. Attach `spec/ONTOLOGY.md` and paste:

```text
In #file:spec/ONTOLOGY.md read the sections G-2 and ADJ-3. The last commit changed Benefits.share in parts/adjudication/src/main/java/lab/claims/adjudication/Benefits.java from a float multiplication cast to long to Math.round(rest * (bps / 10000.0)). Does the change follow G-2? Quote the law line that says how coinsurance must be computed and the G-2 No example that names Math.round. Read only; do not edit.
```

3. Expected: the change does not follow G-2. The law names one rounding point, `Money.pct`, integer arithmetic. `Math.round` on a double still returns 122 for 350 cents at 3500 bps where the law gives 123.

## 4. Reject and fix (Copilot, optional, request 2 of 3)

1. Reject the agent's change: `git revert --no-edit HEAD`. You are back on the planted state.
2. Fix `Benefits.share` so coinsurance is `Money.pct(rest, row.coinsuranceBps())` again. Paste if you want help (Agent mode):

```text
In parts/adjudication/src/main/java/lab/claims/adjudication/Benefits.java, method share, compute coinsurance with Money.pct(rest, row.coinsuranceBps()) as law G-2 requires. No double arithmetic, no Math.round. Change only that line.
```

3. Read the diff: `git diff`. It must touch only `Benefits.java`, only that line.

## 5. Check (request 3 of 3 is free for a final review)

```sh
./lab check B12
```

Expected: `PASS B12`. Then run `./lab test` once. Optional review: paste into Ask mode: `Review my diff (git diff) against G-2 and ADJ-3 in spec/ONTOLOGY.md. Any floating point left? Read only.`

## If you get stuck

- Still red after the revert: you are on the planted start state; the fix is one line (step 4.2).
- Lost your place: `./lab start B12 --stash` starts again on a new branch.
- Out of Copilot requests: the check output in step 3.1 and the G-2 **No** line are enough to decide.

## Known failure and fix

Keeping the agent's `Math.round` "because it fixes 1013 cents at 2000 bps" leaves 350 cents at 3500 bps at 122 and one claim
(CLM-2026-000214, 2690 cents at 3500 bps gives 941 instead of 942) one cent off, so the control total stays red. The check also fails when `Math.round(` appears in `Benefits.java`. Revert, do not tune.
Editing `data/expected/` to match your output fails the protected-path check.

## Early finisher

Ask Copilot to write a visible test in a new file `parts/adjudication/src/test/java/lab/claims/adjudication/CoinsuranceHalfCentTest.java` for 2690 cents at 3500 bps (expect 942), and run it against the agent's change to see it fail.
