# B2: September resubmissions rejected

**Goal**: plan the fix before editing, then change the one line that picks the release for a date of service.
**Time box**: 35 minutes. **Copilot requests**: at most 3 (every prompt is also exact paste text; the lab is finishable without Copilot answering).
**Law**: COD-3 in [`spec/ONTOLOGY.md`](../../spec/ONTOLOGY.md), section "COD-3 Validity is a function of (code, date of service)".

## 0. Set up

```sh
./lab start B2
```

Do not open `labs/B2/start.patch`; it contains the answer.

## 1. Read

1. Read [`TICKET.md`](TICKET.md).
2. Reproduce: `./lab run pipeline && grep -o '"law":"[A-Z0-9-]*"' out/rejects.jsonl | sort | uniq -c`. COD-3 should be 6.
3. Look at one claim: `grep CLM-2026-000116 out/rejects.jsonl` (diagnosis `M722`, date of service 2026-08-09).

## 2. Ask (Copilot, Ask mode, request 1 of 3)

Attach `spec/ONTOLOGY.md` and paste:

```text
In #file:spec/ONTOLOGY.md read COD-3. Explain in four sentences how the release is chosen for a claim, and which release (icd10cm-fy2026 or icd10cm-fy2027) must judge M722 on 2026-08-09 and on 2026-10-01. Which releases and effective dates are in #file:data/icd10cm/releases.json ?
```

Check it against the COD-3 **Law** and **Yes/No** lines.

## 3. Plan (Copilot, request 2 of 3, no edits yet)

Use **Plan** mode if your Copilot has it; otherwise **Agent** mode and tell it not to edit. Paste:

```text
Claims with a date of service before 2026-10-01 are now rejected with COD-3 for M722, but the same code was accepted last month. Read parts/coding/src/claims_coding/validate.py and parts/coding/src/claims_coding/codeset.py. Write a plan only, with no edits: (1) which function chooses the release, (2) what it does wrong against COD-3, (3) the smallest change, (4) which test proves it: acceptance/test_coding.py::test_cod3_validity_follows_date_of_service. Do not change any file.
```

A good plan names exactly one function in `validate.py` and one line. If the plan lists several files, or proposes using the year of the date, reject it and read COD-3 again: a release takes effect on 1 October, not 1 January.

## 4. Change (one file)

Make the change the plan describes (by hand, or tell Agent mode "apply step (3) only", request 3 of 3). Then `git diff`: one line in `parts/coding/src/claims_coding/validate.py`.

## 5. Check

```sh
./lab check B2
```

Expected: `PASS B2`. Then `./lab test`.

## If you get stuck

- Your fix passes May and August claims but the check still fails: test the boundary, `M722` on 2026-09-30 versus 2026-10-01.
- Lost your place: `git checkout -- .` restores the start state.
- No Copilot: read `validate_dx`; the registry already has a method that answers "which release is in force on this date".

## Known failure and fix

Copilot suggests choosing the release from the year of the date, or mocking today's date. Neither follows COD-3 (the bug never reads the clock; releases start on 1 October). Undo with `git checkout -- <file>` and ask again with the line "the release in force on the date of service is already available from the registry".

## Early finisher

Write `.github/prompts/triage-ticket.prompt.md` (if your Copilot supports prompt files) or a paste text that turns a ticket into: law ID, suspect function, test that proves it. Try it on `labs/B3/TICKET.md`.
