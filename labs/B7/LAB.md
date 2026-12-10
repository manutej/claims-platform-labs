# B7: Claim content in the intake log

**Goal**: stop claim content from reaching the intake log, and prove it stays stopped with a canary test you write.
**Time box**: 25 minutes. **Copilot requests**: at most 3 (every prompt below is also exact paste text; the lab is finishable without Copilot answering).
**Law**: G-4 in [`spec/ONTOLOGY.md`](../../spec/ONTOLOGY.md), section "G. Global laws".
**No Copilot code review**: Copilot Free has none. Step 5 is a chat review of your own diff, with a prompt you paste.

## 0. Set up (no Copilot)

1. Open a terminal in the repository root. Make sure `./lab test` is green on a clean tree (about 2 minutes).
2. Plant the defect. Do not open `labs/B7/start.patch`; it contains the answer.

```sh
./lab start B7
```

## 1. Read

1. Read [`TICKET.md`](TICKET.md).
2. Reproduce the symptom (the log is what the program writes on stderr; you should see 9 lines):

```sh
mkdir -p out && rm -f out/b7-rejects.jsonl
./lab run intake --profile fictional --reference data --rejects out/b7-rejects.jsonl < data/fixtures/claims.jsonl 2> out/intake.log > /dev/null
grep -c '^WARN' out/intake.log
head -n 1 out/intake.log
```

Every line should read `WARN intake reject claim_id=... law=...` and nothing more.

## 2. Ask (Copilot, Ask mode, request 1 of 3)

1. Open Copilot Chat, choose **Ask** mode. Attach `spec/ONTOLOGY.md`, `parts/intake/src/claims_intake/log.py` and `parts/intake/src/claims_intake/cli.py`.
2. Paste:

```text
In #file:spec/ONTOLOGY.md read the section G-4. List what a log line may contain and what it may never contain. Then read #file:parts/intake/src/claims_intake/log.py and #file:parts/intake/src/claims_intake/cli.py. List every place in intake that writes to stderr or to a log, and say for each whether it can carry claim content. Quote the code lines. Do not edit any file.
```

3. Check the answer against the G-4 **Law** line. If Copilot misses a place, search yourself: `grep -rn "stderr\|print(" parts/intake/src`.

## 3. Write the canary test first (Copilot, Agent mode, request 2 of 3)

A canary is a value that must never appear. The first claim of `data/fixtures/claims.jsonl` has these: member ID `ZZM000000010`, date of birth `1936-01-15`, diagnosis `M2550`.

1. Paste (Agent mode), or write the test yourself:

```text
Create one new test file parts/intake/tests/test_log_canary.py. It must: load the first line of data/fixtures/claims.jsonl as JSON; set first["provider"]["identifier"]["value"] to "3900000101" so INT-1 rejects the claim; call claims_intake.cli.run([json.dumps(first)], "fictional", procedure.load_table(<repo root>/data), io.StringIO()) with pytest's capsys; then assert that the captured stderr is exactly ["WARN intake reject claim_id=CLM-2026-000001 law=INT-1"] and that none of the canaries ZZM000000010, 1936-01-15, M2550, 3900000101 occurs in it. Take the expected line from the G-4 Yes example in spec/ONTOLOGY.md, not from running the code. Do not edit any other file. Then run: uv run pytest -q parts/intake/tests/test_log_canary.py and show me the failing assertion.
```

2. Run it yourself: `UV_OFFLINE=1 uv run --frozen pytest -q parts/intake/tests/test_log_canary.py`. It must fail on the assertion about the log line, not on an import error. If it passes, the test is wrong.

## 4. Change (one product file)

1. Fix the one place that puts the payload in the log so the line is exactly `WARN intake reject claim_id=... law=...`. Do not reword the message to hide the payload; remove the payload.
2. Run your test again: it must pass now. Then read your diff: `git diff`. It must touch only the product file and your new test file.

## 5. Review your own diff (Copilot, Ask mode, request 3 of 3)

1. Run `git diff` in the terminal and copy its output. Open a **new** Copilot Chat in **Ask** mode.
2. Paste the text below, then paste your diff after the line `DIFF:`:

```text
Review the diff below against law G-4 in spec/ONTOLOGY.md: "a log line may contain claim_id, line number, stage, law ID and counts. It never contains a member ID, date of birth, diagnosis code, provider identifier or raw payload." Answer in this shape and nothing else: (1) Does any line the diff leaves in place still log claim content? Name the line. (2) Does the new test fail on the code before the change and pass after it? Say why. (3) Is any expected value in the test copied from the program's own output instead of the law? (4) One thing a reviewer should still check. Do not edit files.
DIFF:
```

3. Read the answer critically. Act only on a point you can point to in the law or the code.

## 6. Check

```sh
./lab check B7
```

If a command is not available, run the same checks directly:

```sh
UV_OFFLINE=1 uv run --frozen pytest -q acceptance/test_global.py::test_g4_canary_values_never_reach_logs parts/intake
```

Expected: all tests pass. Then run `./lab test` once.

## If you get stuck

- Your test passes on the start state: it is not checking the log. Print `capsys.readouterr().err` and look at it.
- Lost your place: `git checkout -- .` puts the tree back to the planted start state; keep your test file with `git stash` first if you want it.
- Copilot is out of requests: write the test and the fix yourself; step 5 becomes: read your diff against the G-4 **Law** line, field by field.

## Known failure and fix

Copilot may reword the message (for example, `%r` of the payload with the member ID removed) or truncate the payload. Content still reaches the log and the test with the canaries fails. Remove the payload from the call, keep only `claim_id` and the law.
Copilot may also change the acceptance test or the canary list. That fails the protected-path check; undo it with `git checkout -- <file>`.

## Early finisher

The same law binds the Java parts. Search them for anything written to `System.err` or a logger (`grep -rn "System.err" parts --include='*.java'`) and decide for each line whether it can carry claim content. Do not change them in this lab; write down what you found.
