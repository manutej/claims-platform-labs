# B3: Two runs of one file disagree

**Goal**: write the failing test first, then fix the cache that makes results depend on claim order.
**Time box**: 30 minutes. **Copilot requests**: at most 3 (every prompt is also exact paste text; the lab is finishable without Copilot answering).
**Law**: COD-3 in [`spec/ONTOLOGY.md`](../../spec/ONTOLOGY.md): "Every cache is keyed by release ... The result is the same whatever order claims arrive in."

## 0. Set up

```sh
./lab start B3
```

Do not open `labs/B3/start.patch`; it contains the answer. Run `./lab test`: it is green (the visible tests have a blind spot, which is the point).

## 1. Read

1. Read [`TICKET.md`](TICKET.md) and run its commands. You should see ten flipping claims.
2. Release files: `data/icd10cm/releases.json`. `M722` is billable in `fy2026.tsv` and a header (not billable) in `fy2027.tsv`.

## 2. Ask (Copilot, Ask mode, request 1 of 3)

Attach `spec/ONTOLOGY.md`, `parts/coding/src/claims_coding/codeset.py`, and paste:

```text
Read the COD-3 section of #file:spec/ONTOLOGY.md and #file:parts/coding/src/claims_coding/codeset.py. Which module-level state in codeset.py can make is_billable return a different answer for the same (code, table) depending on what was asked before? Name it, and say which COD-3 sentence it breaks. Do not propose a fix yet.
```

## 3. Test first (Copilot, Agent mode, request 2 of 3)

Create `parts/coding/tests/test_release_cache.py`. Ask Copilot to write the test; it must fail on the current code:

```text
Create parts/coding/tests/test_release_cache.py with one pytest test for claims_coding.codeset.is_billable. Use data/icd10cm/fy2026.tsv and data/icd10cm/fy2027.tsv (build the paths from Path(__file__).resolve().parents[3] / "data" / "icd10cm"). M722 is billable in FY2026 and not billable in FY2027. In one process, call is_billable for M722 with the FY2026 table, then the FY2027 table, then the FY2026 table again, and assert True, False, True. Add type hints and a docstring citing COD-3. Do not edit any other file.
```

Run it and **see it fail**:

```sh
UV_OFFLINE=1 uv run --frozen pytest -q parts/coding/tests/test_release_cache.py
```

If it passes, the test is wrong (it never asks two releases about one code in one process): fix the test before touching product code. Read the failing assertion line; it must be the FY2027 one.

## 4. Change (one product file)

Fix the cache in `parts/coding/src/claims_coding/codeset.py` so no answer is shared between releases (request 3 of 3, optional: inline chat on the function, "key every cache by the release table, never by code alone, per COD-3"). Read `git diff`: product change in `codeset.py` only, plus your new test file. Do not clear the cache "to be safe".

## 5. Check

```sh
./lab check B3
```

Expected: `PASS B3`. The check does not run your new test against the start state; you did that in step 3. Then `./lab test`.

## If you get stuck

- Your test passes on the start state: it calls the same table twice, or one release only. It must ask both tables about `M722` in one process.
- Lost your place: `git checkout -- .` restores the start state (your new test file stays; delete it with `git clean -f parts/coding/tests`).
- No Copilot: write the three-assert test by hand from the reference lines above.

## Known failure and fix

Copilot proposes `_ANSWERS.clear()` at the top of `is_billable`, or a `@lru_cache` with `maxsize=0`. The tests go green, but the cache is gone and the cause hidden. Ask again: "keep the cache, key it by the table".

## Early finisher

Make the test cover both orders (FY2027 first, then FY2026) and a code that is in neither table. Then add a test that two different `releases.json` rows never share an answer.
