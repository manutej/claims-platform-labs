# G1: Review an agent-built appeals service against its laws

**Goal:** use the `law-keeper` custom agent to find two law violations in an agent-built service, then repair them.
**Time box:** 45 minutes. **Copilot requests:** at most 3 (review, repair, optional re-review). Copilot Free has no cloud agent: everything here is local, in VS Code.
**Done when:** `./lab check G1` prints `PASS G1`.

Laws: APL-1, APL-2, APL-3 (`spec/ONTOLOGY.md`, APL section), S-4, CON-1.

## 0. Start

```
./lab start G1
```

This adds the first agent build in `parts/appeals/` and its acceptance tests. Open `labs/G1/TICKET.md`.

## 1. Read (10 min, no Copilot)

1. Read the three APL laws and their Yes and No examples in `spec/ONTOLOGY.md` (search for `## APL`).
2. Read `parts/appeals/src/claims_appeals/decide.py` (about 100 lines). Note where each law is applied.
3. Run the service's own tests, then the acceptance tests:
   ```
   PYTHONPATH=parts/appeals/src uv run pytest -q parts/appeals/tests
   ./lab check G1
   ```
   The own tests pass; the check fails. Both failures name a law. Do not fix anything yet.

## 2. Review with the custom agent (Copilot request 1, `law-keeper` chosen in the agent picker)

4. In Copilot Chat, open the agent picker and choose `law-keeper` (defined in `.github/agents/law-keeper.agent.md`). Attach `parts/appeals/src/claims_appeals/decide.py` and paste:

   ```
   Review parts/appeals/src/claims_appeals/decide.py against APL-1, APL-2 and APL-3 in spec/ONTOLOGY.md.
   Use your table format. For every row that breaks, quote the Yes or No example it violates.
   ```

5. Read the table. You need two `breaks` rows: one for APL-1 and one for APL-3. Compare with `labs/G1/law-keeper-run.md`.
6. No `law-keeper` in the picker, no quota, or a different answer? Use `labs/G1/law-keeper-run.md` as the review. Nothing else in this lab needs Copilot to answer correctly.

## 3. Change (Copilot request 2, Agent mode, or by hand)

Switch the picker from `law-keeper` back to **Agent**.

7. For each `breaks` row, write down the law ID, the example it violates, and the line.
8. Paste:

   ```
   Fix the two defects in parts/appeals/src/claims_appeals/decide.py and nothing else:
   (1) APL-1: an appeal filed on day 180 must be considered; only day 181 and later is dismissed.
   (2) APL-3: submitting the same appeal ID again must return the first decision and add no money.
   Do not edit tests, acceptance, contracts or data. Then run: ./lab check G1
   ```

9. By hand: change one comparison and add an early return in `AppealService.submit`.

## 4. Check

10. ```
    ./lab check G1
    ```
    `PASS G1` means: `test_apl1_*`, `test_apl2_*`, `test_apl3_*` pass; the S-4 and CON-1 seam tests still pass; protected paths are untouched.
11. Optional size check: `parts/appeals/src` stays under 400 lines (it is about 120).

## If you get stuck

- The check names the failing test; its assertion message states the expected value.
- `protected path changed: acceptance/...`: you edited a test to get green. Undo: `git checkout HEAD -- acceptance`.
- Agent edits many files: reply `Revert everything except decide.py.`
- `law-keeper` proposes code: it is read-only and should not; ignore the code and use its table.

## Known failure and fix

A second submit that "returns the same decision" but still adds to `total_cents` fixes the output and not the money. APL-3 is about the total: the early return must come before the addition.

## Early finisher

Add one test in `parts/appeals/tests/test_decide.py` for day 180 and one for a repeated appeal ID. Then ask `law-keeper` whether APL-2 is proven for a paid line, and name the test.
