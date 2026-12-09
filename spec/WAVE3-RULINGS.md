# Wave 3 rulings (orchestrator)

## W3-1 Which duplicate INT-2 keeps (P-3 against INT-2)

- **Conflict**: INT-2 kept "the first claim in input order"; P-3 replays the batch sorted by claim ID and by DOS
  and requires the same records. With two duplicates, the kept claim depends on order, so P-3 cannot hold.
- **Ruling**: INT-2 keeps the claim with the **lowest claim ID** among duplicates; the others are rejected. The
  result no longer depends on input order, so P-3 holds as written ("the same set of records").
- **Reason**: order independence is what G-1 and P-3 ask of every stage; "lowest ID" is one rule a learner can
  check by eye, and it needs no clock or arrival data.
- **Files**: `ONTOLOGY.md` INT-2 Law ("the first claim in input order is the one kept" becomes "the claim with the
  lowest claim ID is kept"). **Tests**: the INT-2 test feeds the duplicates in reverse ID order and asserts the
  lower ID is kept; any golden that changes is regenerated in the same commit as the amendment and the change
  explained.
