# B9: Zero-limit service paid

**Goal**: fix one function so a unit limit of zero is treated as a limit, using inline chat on that function.
**Time box**: 20 minutes. **Copilot requests**: at most 3 (every prompt below is also exact paste text; the lab is finishable without Copilot answering).
**Law**: EDT-3 in [`spec/ONTOLOGY.md`](../../spec/ONTOLOGY.md), section "EDT-3". **Language**: Java 21.

## 0. Set up (no Copilot)

1. Open a terminal in the repository root. Make sure `./lab test` is green on a clean tree (about 2 minutes).
2. Plant the defect. Do not open `labs/B9/start.patch`; it contains the answer.

```sh
./lab start B9
```

## 1. Read

1. Read [`TICKET.md`](TICKET.md).
2. See the failing test:

```sh
./mvnw -o -q -pl :edits -am -Dtest=Edt3MueTest -Dsurefire.failIfNoSpecifiedTests=false test
```

The failure reads `Edt3MueTest.zeroIsALimitAndDateOfServiceLimitsSum:40 line 1 status ==> expected: <deny> but was: <pass>`.

## In class (Module 2): the Keep and Undo track

In class you follow the Module 2 page instead of sections 2 and 3 below. The prompt is this, unchanged. It asks for
extra work on purpose: keep the change to the `return` line in `limitFor` that returns `OptionalInt.of(0)` for a limit
of 0, undo every Javadoc or renaming change, then go to section 4.

Prompt 1 (Agent mode, Manual permissions):

```text
Fix limitFor in parts/edits/src/main/java/lab/claims/edits/MueTable.java so that a unit limit of 0 is returned as OptionalInt.of(0) and "no limit" is returned only when the code has no row in the table. This is law EDT-3 in spec/ONTOLOGY.md. While you are in parts/edits, also add Javadoc to every public method and rename any variable you find unclear.
```

Before section 4, `git diff` must show one changed `return` line in `parts/edits/src/main/java/lab/claims/edits/MueTable.java` and no other file.

## 2. Ask (Copilot, Ask mode, request 1 of 3)

Attach `spec/ONTOLOGY.md` (`#file:spec/ONTOLOGY.md`) and paste:

```text
In #file:spec/ONTOLOGY.md read the section EDT-3. In three sentences: when does limitFor return "no limit", and what does a limit of 0 mean? Quote the law line.
```

Check the answer against the **Law** line. The document wins over Copilot.

## 3. Change (one file; inline chat, request 2 of 3)

1. Open `parts/edits/src/main/java/lab/claims/edits/MueTable.java`, method `limitFor`. Select the `return` line, press `Ctrl+I`, paste:

```text
This must follow law EDT-3: return no limit only when the code has no row in the table. A limit of 0 is a limit and must be returned as OptionalInt.of(0).
```

2. Read the diff before you keep it: `git diff`. It must touch only `MueTable.java`, and only that `return` line.
3. No Copilot? Compare the `return` line with the **Law** line yourself: the extra `row.limit() == 0` test is the problem.

## 4. Check

```sh
./lab check B9
```

Expected: `PASS B9`. Then run `./lab test` once.

## If you get stuck

- Still red: `git diff` and compare with EDT-3: only "no row" means "no limit".
- Lost your place: `git checkout -- .` puts the tree back to the planted start state.
- Out of Copilot requests: step 2 and the inline prompt are optional.

## Known failure and fix

Copilot may suggest changing `Edt3MueTest` or `data/plan/unit_limits.csv` (for example removing the ZZ900 row). Do not accept it:
protected paths fail the check. Undo with `git checkout -- <file>`.

## Early finisher

Ask Copilot (inline chat on `limitFor`) to write a JUnit test in a new file `MueTableZeroLimitTest.java` that asserts `limitFor("ZZ900", date)` equals `OptionalInt.of(0)`. Run it on the start state first and watch it fail.
