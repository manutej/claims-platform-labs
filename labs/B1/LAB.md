# B1: Fracture claims rejected

**Goal**: find and fix the one function that shortens diagnosis codes, using the law text to decide what is right.
**Time box**: 30 minutes. **Copilot requests**: at most 3 (every prompt below is also exact paste text; the lab is finishable without Copilot answering).
**Law**: COD-1 (cause) and COD-2 (the reject you see), in [`spec/ONTOLOGY.md`](../../spec/ONTOLOGY.md), section "COD. Coding".

## 0. Set up (no Copilot)

1. Open a terminal in the repository root (`claims-platform`). Make sure `./lab test` is green on a clean tree.
2. Plant the defect on a new branch. Do not open `labs/B1/start.patch`; it contains the answer.

```sh
./lab start B1
```

## 1. Read

1. Read [`TICKET.md`](TICKET.md).
2. Reproduce the symptom. This prints the number of rejects per law; COD-2 should be 57.

```sh
./lab run pipeline && grep -o '"law":"[A-Z0-9-]*"' out/rejects.jsonl | sort | uniq -c
```

3. Find the claim from the ticket: `grep CLM-2026-000009 out/rejects.jsonl`. Its diagnosis was submitted as `S7001XA`.

## In class (Module 2): the Keep and Undo track

In class you follow the Module 2 page instead of sections 2 to 4 below. The prompts are these, unchanged. Prompt 1
asks for extra work on purpose: keep the one-line fix, undo everything else, then go to section 5.

Prompt 1 (Agent mode, Manual permissions):

```text
Fix the bug that makes the coding stage reject fracture claims with COD-2 (57 rejects, expected 3). The law is COD-1 in spec/ONTOLOGY.md. While you are in parts/coding, also add type hints and a docstring to every function that lacks one, and add a short usage section to README.md.
```

Prompt 2 (checkpoint drill; afterwards use Restore Checkpoint on this request):

```text
Add the comment "# checkpoint drill" as the first line of parts/coding/src/claims_coding/age.py. Change nothing else.
```

Prompt 3 (only if the agent fixed the bug with `[:7]`):

```text
normalize() must follow COD-1: trim, upper-case, remove one dot, nothing else. Remove the slice instead of resizing it.
```

Before section 5, `git diff` must show one removed and one added line in `parts/coding/src/claims_coding/normalize.py` and no other file.

## 2. Ask (Copilot, Ask mode, request 1 of 3)

1. Open Copilot Chat, choose **Ask** mode. Attach `spec/ONTOLOGY.md` (drag it into the chat, or type `#file:spec/ONTOLOGY.md`).
2. Paste:

```text
In #file:spec/ONTOLOGY.md read the sections COD-1 and COD-2. In four sentences: what must normalize() do to a diagnosis code, and what must it never do? Then give the result normalize() must return for each of: s72.001a, T36.0X1A, W01.0XXA, S7001XA. Quote the law lines you used.
```

3. Check the answer against the **Law** and **Yes** lines of COD-1. If Copilot disagrees with the document, the document wins.

## 3. Find (Copilot, Agent mode, request 2 of 3)

1. Switch to **Agent** mode. Do not allow it to edit files yet (answer "Cancel" if it proposes an edit).
2. Paste:

```text
Claim CLM-2026-000009 has the diagnosis S7001XA and is rejected with COD-2, but S7001XA is a real billable code. Read parts/coding/src/claims_coding/normalize.py, validate.py and codeset.py. Trace what happens to the string S7001XA from normalize() to the COD-2 check. Name the function and the line that changes the code. Do not edit any file.
```

3. You should end up at `normalize()` in `parts/coding/src/claims_coding/normalize.py`. If Copilot blames another file, open `normalize.py` yourself and compare it with the COD-1 **Law** line.

## 4. Change (one file)

1. Fix `normalize()` so it follows COD-1. Optional Copilot (inline chat, request 3 of 3): select the `return` line, press `Ctrl+I`, paste:

```text
Make this follow COD-1: trim, upper-case, remove one dot, nothing else. Never shorten the text.
```

2. Read the diff before you keep it: `git diff`. It must touch only `parts/coding/src/claims_coding/normalize.py`, and only that `return` line.

## 5. Check

```sh
./lab check B1
```

The first failing test is printed. Expected at the end: `PASS B1`. To see the counts again, repeat step 1.2: COD-2 should be back to 3. Then run `./lab test` once.

## If you get stuck

- Tests still red: run `git diff` and compare with the COD-1 **Law** line. The text must come out exactly as the **Yes** lines say.
- Lost your place: `git checkout -- .` puts the tree back to the planted start state (the `start B1` commit). `./lab solution B1` is for instructors; use it only when told to.
- Copilot is out of requests or unavailable: steps 2 and 3 are optional. Open `normalize.py` and read it against COD-1.

## Known failure and fix

Copilot may propose changing the test, the data, or `validate.py` to accept the 6-character code, or may change `[:6]` to `[:7]`. Do not accept any of these.
Editing tests or data fails the protected-path check; `[:7]` still cuts longer text and `test_malformed_code_is_refused_and_later_claims_are_still_coded` stays red. Undo with `git checkout -- <file>`, then remove the slice instead of resizing it.

## Early finisher

Add a visible test `parts/coding/tests/test_normalize.py` with the three COD-1 **Yes** examples and one 7-character code with a placeholder `X`. Write it before you fix the function and watch it fail, then fix and watch it pass.
