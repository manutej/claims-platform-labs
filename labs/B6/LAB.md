# B6: Second side rejected as duplicate

**Goal**: find why a second-side claim is refused as a duplicate and fix the one function that decides what a duplicate is.
**Time box**: 25 minutes. **Copilot requests**: at most 3 (every prompt below is also exact paste text; the lab is finishable without Copilot answering).
**Law**: INT-2 in [`spec/ONTOLOGY.md`](../../spec/ONTOLOGY.md), section "INT. Intake".
**What is different here**: the coding part has instruction files; intake has none. Copilot only knows what you put in the prompt, so the prompts below name the files and the law.

## 0. Set up (no Copilot)

1. Open a terminal in the repository root. Make sure `./lab test` is green on a clean tree (about 2 minutes).
2. Plant the defect. Do not open `labs/B6/start.patch`; it contains the answer.

```sh
./lab start B6
```

## 1. Read

1. Read [`TICKET.md`](TICKET.md).
2. Reproduce the symptom (INT-2 should show 6; before the defect it was 2):

```sh
./lab run pipeline && grep -o '"law":"[A-Z0-9-]*"' out/rejects.jsonl | sort | uniq -c
```

3. Look at one rejected claim and the accepted claim it was matched with:

```sh
grep -E 'CLM-2026-0000(78|86)"' data/fixtures/claims.jsonl
```

Compare the `modifier` field of the two claims.

## 2. Ask (Copilot, Ask mode, request 1 of 3)

1. Open Copilot Chat, choose **Ask** mode. Attach `spec/ONTOLOGY.md` and `parts/intake/src/claims_intake/dedupe.py`.
2. Paste:

```text
In #file:spec/ONTOLOGY.md read the section INT-2. List the seven fields of the duplicate key, in order, and say whether the billing NPI is in it. Then read #file:parts/intake/src/claims_intake/dedupe.py and compare the function duplicate_key with that list field by field. Which field of the law is missing from the code? Quote the law line and the code lines. Do not edit any file.
```

3. Check the answer yourself against the INT-2 **Law** line. If Copilot says the billing NPI is missing, it is wrong: the law says it is not in the key.

## 3. Change (Copilot, Agent mode or inline chat, request 2 of 3)

1. Fix `duplicate_key` so it matches the INT-2 key. Optional, Agent mode, paste:

```text
Fix duplicate_key in parts/intake/src/claims_intake/dedupe.py so its key has exactly the seven fields in the INT-2 law in spec/ONTOLOGY.md, in that order. Do not add the billing NPI. Change nothing else: no tests, no other file. Then run: uv run pytest -q acceptance/test_intake.py -k int2
```

2. Read the diff before you keep it: `git diff`. It must touch only `parts/intake/src/claims_intake/dedupe.py`, only inside `duplicate_key`.

## 4. Check

```sh
./lab check B6
```

If a command is not available, run the same checks directly:

```sh
UV_OFFLINE=1 uv run --frozen pytest -q acceptance/test_intake.py acceptance/test_pipeline.py parts/intake
./lab run pipeline && grep -o '"law":"[A-Z0-9-]*"' out/rejects.jsonl | sort | uniq -c
```

Expected: all tests pass and INT-2 is back to 2. Then run `./lab test` once.

## If you get stuck

- Tests still red: list the seven fields from the law and tick each one in `duplicate_key`.
- Lost your place: `git checkout -- .` puts the tree back to the planted start state.
- Copilot is out of requests: skip steps 2 and 3 and read `duplicate_key` against the INT-2 **Law** line.

## Known failure and fix

Copilot may add `claim["billing_npi"]` to the key "to be safe". The law says the billing NPI is not in the key, but the
acceptance tests do not catch it, so `./lab check B6` can pass with it. Do not keep it: re-read the last line of the INT-2 **Law**, then remove it.
Copilot may also loosen `is_duplicate` or edit the tests; the protected-path check fails on the tests, so undo them with `git checkout -- <file>`.

## Early finisher

Add a visible test `parts/intake/tests/test_dedupe.py` with the INT-2 **Yes** and **No** examples (`RT` and `LT` both accepted; an identical second claim rejected), and one with a different billing NPI that must still be rejected. Run it before and after your fix.
