# B4: Header code accepted

**Goal**: make a weak test strong enough to catch the bug, then fix the bug.
**Time box**: 20 minutes. **Copilot requests**: at most 3 (every prompt is also exact paste text; the lab is finishable without Copilot answering).
**Law**: COD-2 in [`spec/ONTOLOGY.md`](../../spec/ONTOLOGY.md), section "COD-2 Only billable codes are valid".

## 0. Set up

```sh
./lab start B4
```

Do not open `labs/B4/start.patch`. Run `./lab test`: it is green, including the test you are about to read.

## 1. Read

1. Read [`TICKET.md`](TICKET.md).
2. Open `parts/coding/tests/test_codeset.py` (15 lines). Open the first lines of `data/icd10cm/fy2026.tsv`: the third column, `billable`, is 0 for headers like `A00` and 1 for codes like `A000`.

## 2. Ask (Copilot, Ask mode, request 1 of 3)

Attach `parts/coding/tests/test_codeset.py`, `parts/coding/src/claims_coding/codeset.py` and `spec/ONTOLOGY.md`, and paste:

```text
Using the COD-2 section of #file:spec/ONTOLOGY.md, review #file:parts/coding/tests/test_codeset.py. Which wrong implementations of is_billable would still pass this test? Give two concrete examples. Then list the three COD-2 "No" examples that a stronger test must include.
```

Expected: it says an implementation that treats every row of the table as billable passes, and it lists `S72001`, `T360X1`, and a header like `A00`.

## 3. Strengthen the test first (Copilot, Agent mode, request 2 of 3)

```text
In parts/coding/tests/test_codeset.py add one test, test_header_codes_are_not_billable, that asserts is_billable is False for S72001, T360X1 and A00 using the same FY2026 table path the existing test uses. Add nothing else and do not change any other file. Then run: UV_OFFLINE=1 uv run --frozen pytest -q parts/coding/tests/test_codeset.py
```

Read the result: the new test must **fail** now. If it passes, it is not testing headers; fix the test before moving on.

## 4. Change (one product file)

Find the one line in `parts/coding/src/claims_coding/codeset.py` that decides which rows count as billable and fix it (optional request 3 of 3: select the function, `Ctrl+I`, "only rows with billable = 1 are billable, per COD-2"). `git diff`: `codeset.py` and `test_codeset.py` only.

## 5. Check

```sh
./lab check B4
```

Expected: `PASS B4`. Then `./lab test`.

## If you get stuck

- Your new test passes before the fix: check you assert `not is_billable(...)` for codes whose third column is 0.
- Lost your place: `git checkout -- .` restores the start state (your test edits are lost with it).
- No Copilot: write the three asserts by hand.

## Known failure and fix

Copilot weakens the test to make it pass (for example it deletes the header codes or asserts `True`), or edits `data/icd10cm/`. Protected paths stop the data edit; for the test, read the diff and put the asserts back.

## Early finisher

Add a test that `M722` is billable in `fy2026.tsv` and not billable in `fy2027.tsv` (a code that changed status between releases).
