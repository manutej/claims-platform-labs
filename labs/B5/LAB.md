# B5: 17-year-olds fail the age edit

**Goal**: fix the one function that computes age so the 17-year-old well-child visits are accepted and the 18-year-old is still rejected.
**Time box**: 25 minutes. **Copilot requests**: at most 3 (every prompt below is also exact paste text; the lab is finishable without Copilot answering).
**Law**: COD-5 in [`spec/ONTOLOGY.md`](../../spec/ONTOLOGY.md), section "COD. Coding".

## 0. Set up (no Copilot)

1. Open a terminal in the repository root. Make sure `./lab test` is green on a clean tree (about 2 minutes).
2. Plant the defect. Do not open `labs/B5/start.patch`; it contains the answer.

```sh
./lab start B5
```

## 1. Read

1. Read [`TICKET.md`](TICKET.md).
2. Reproduce the symptom:

```sh
mkdir -p out && rm -f out/b5-rejects.jsonl
./lab run coding --reference data --rejects out/b5-rejects.jsonl < labs/B5/well-child.jsonl > out/b5-coded.jsonl
cat out/b5-rejects.jsonl
```

You should see three rejects. By COD-5 only `CLM-2026-000903` should be rejected.

## 2. Ask (Copilot, Ask mode, request 1 of 3)

1. Open Copilot Chat, choose **Ask** mode. Attach `spec/ONTOLOGY.md` (drag it into the chat, or type `#file:spec/ONTOLOGY.md`).
2. Paste:

```text
In #file:spec/ONTOLOGY.md read the section COD-5. In three sentences: how is age computed, and what happens to a 29 February birthday in a common year? Then give the age for each of these (date of birth, date of service): (2008-11-20, 2026-11-19), (2008-11-20, 2026-11-20), (2008-02-29, 2026-02-28), (2008-02-29, 2026-03-01), (2008-02-29, 2028-02-29). Quote the law lines you used.
```

3. Expected: 17, 18, 17, 18, 20. If Copilot disagrees, the document wins: "age is the number of birthdays reached on or before the DOS".

## 3. Find and change (Copilot, Agent mode, request 2 of 3)

1. Switch to **Agent** mode. Paste:

```text
Claim CLM-2026-000901 (date of birth 2008-11-20, date of service 2026-11-19) is rejected with COD-5, but the member is 17 and the pediatric list allows 0 to 17. Read parts/coding/src/claims_coding/age.py. Find the function that computes the age and say what is wrong with it compared with the COD-5 law in spec/ONTOLOGY.md. Then fix only that function so it counts birthdays reached on or before the date of service, with the 29 February rule. Do not edit any test, any file under data/ or contracts/, or any other file. Run: uv run pytest -q acceptance/test_coding.py -k cod5
```

2. If Agent mode is unavailable, open `age.py` yourself: the function is `age_on`.
3. Read the diff before you keep it: `git diff`. It must touch only `parts/coding/src/claims_coding/age.py`, and only `age_on`.

## 4. Check

```sh
./lab check B5
```

If a command is not available, run the same checks directly:

```sh
UV_OFFLINE=1 uv run --frozen pytest -q acceptance/test_coding.py -k cod5
rm -f out/b5-rejects.jsonl
./lab run coding --reference data --rejects out/b5-rejects.jsonl < labs/B5/well-child.jsonl
cat out/b5-rejects.jsonl
```

Expected: the test passes and only `CLM-2026-000903` is rejected. Then run `./lab test` once.

## If you get stuck

- Test still red: compare your output with the five ages in step 2. Find the first pair that is wrong; that pair is the case your fix does not cover.
- Lost your place: `git checkout -- .` puts the tree back to the planted start state.
- Copilot is out of requests: skip steps 2 and 3 and read `age_on` against the COD-5 **Law** line.

## Known failure and fix

Copilot may "fix" the age by dividing by 365.25, which looks closer to correct. It passes the 17-year-old in the ticket but gives 17 for a member on the 18th birthday (2008-11-20 to 2026-11-20), so `test_cod5_age_boundaries_and_leap_day` stays red. Do not accept it. Replace the day arithmetic with a comparison of (month, day) pairs: the year difference, minus one if the birthday has not been reached.
Copilot may also change the test or `data/mce/age_edits.tsv`. That fails the protected-path check; undo it with `git checkout -- <file>`.

## Early finisher

Add a visible test `parts/coding/tests/test_age.py` with the COD-5 **Yes** and **No** ages from step 2. Write it before the fix and watch it fail.
