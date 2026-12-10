# B8: Paid on never-bypass pairs

**Goal**: in a Java part you do not know, find the one function that decides whether a modifier lifts a pair denial, and restore the EDT-2 rule.
**Time box**: 35 minutes. **Copilot requests**: at most 3 (every prompt below is also exact paste text; the lab is finishable without Copilot answering).
**Law**: EDT-2 in [`spec/ONTOLOGY.md`](../../spec/ONTOLOGY.md), section "EDT-2". **Language**: Java 21; you do not need to know Java.

## 0. Set up (no Copilot)

1. Open a terminal in the repository root. Make sure `./lab test` is green on a clean tree (about 2 minutes).
2. Plant the defect. Do not open `labs/B8/start.patch`; it contains the answer.

```sh
./lab start B8
```

## 1. Read

1. Read [`TICKET.md`](TICKET.md).
2. See the failing test (about 40 seconds):

```sh
./mvnw -o -q -pl :edits -am -Dtest=Edt2ModifierTest -Dsurefire.failIfNoSpecifiedTests=false test
```

The first failure reads `Edt2ModifierTest.bypassRequiresIndicatorOne:36 line 2 status ==> expected: <deny> but was: <pass>`.

## 2. Ask (Copilot, Ask mode, request 1 of 3)

1. Open Copilot Chat, choose **Ask** mode. Attach `spec/ONTOLOGY.md` (drag it into the chat, or type `#file:spec/ONTOLOGY.md`).
2. Paste:

```text
In #file:spec/ONTOLOGY.md read the section EDT-2. In four sentences: when may a modifier lift the denial of a column-two line, and when may it never? Then say what happens for each of: pair indicator 1 with XS; pair indicator 0 with XS; pair indicator 9 with XU; pair indicator 1 with RT. Quote the law lines you used.
```

3. Check the answer against the **Law** and **No** lines of EDT-2. If Copilot disagrees with the document, the document wins.

## 3. Find (Copilot, Agent mode, request 2 of 3)

1. Switch to **Agent** mode. Do not allow edits (answer "Cancel" if it proposes one).
2. Paste:

```text
Claim CLM-2026-000085 has a line for ZZ121 with modifier XS. The pair ZZ120/ZZ121 has indicator 0 in data/plan/ptp_pairs.csv, so the line must be denied, but the edits stage passes it. The Java code is in parts/edits/src/main/java/lab/claims/edits/. Explain in plain words how the code decides whether a modifier lifts a denial (start at PtpEdit.java), name the one method where that decision is made, and say which condition from law EDT-2 is missing. Do not edit any file.
```

3. You should end at `bypassLifts` in `parts/edits/src/main/java/lab/claims/edits/PtpEdit.java`. If Copilot blames another file, open that method yourself and compare it with the EDT-2 **Law** line.

## 4. Change (one file)

1. Fix the method so a denial is lifted only when the pair allows a bypass (indicator 1, the code already has `pair.allowsBypass()`) and a bypass modifier is present. Optional Copilot (inline chat, request 3 of 3): select the method body, press `Ctrl+I`, paste:

```text
Make this follow law EDT-2: the denial is lifted only if the pair allows a bypass AND a bypass modifier is present.
```

2. Read the diff before you keep it: `git diff`. It must touch only `PtpEdit.java`, and only that `return` line.

## 5. Check

```sh
./lab check B8
```

Expected: `PASS B8`. Then run `./lab test` once.

## If you get stuck

- Still red: run `git diff` and compare with the EDT-2 **Law** line. Both conditions are needed.
- Lost your place: `git checkout -- .` puts the tree back to the planted start state.
- Copilot is out of requests: steps 2 and 3 are optional. Open `PtpEdit.java`; the method names say what they do.
- Maven says it cannot resolve `contract-java`: keep `-am` in the command.

## Known failure and fix

Copilot may propose editing `Edt2ModifierTest` or `data/plan/ptp_pairs.csv` so the failing case disappears. Do not accept this.
Editing tests or data fails the protected-path check. Undo with `git checkout -- <file>`, then fix the method.

## Early finisher

Ask Copilot (Ask mode) which law a pair with indicator 9 follows and which test proves it. Open that test, then change the
method temporarily to `pair.indicator() != 0 && bypassModifierPresent` and see which test goes red. Undo it.
