# B3: Two runs of one file disagree

- **Symptom**: the same input file, run twice with the claims in a different order, gives different rejects. Nothing was
  deployed between the runs. The nightly batch (one order) and the reprocess (another order) disagree.
- **Law**: COD-3, in [`spec/ONTOLOGY.md`](../../spec/ONTOLOGY.md), section COD-3: "The result is the same whatever order
  claims arrive in" and "Every cache is keyed by release, never by code alone."
- **Scope**: coding stage. No visible test fails today; that is part of the problem.

## Evidence (real run, 236 claims, coding stage fed the same 227 intake-accepted claims in two orders)

```sh
mkdir -p out/b3
./lab run intake --profile fictional --reference data --rejects out/b3/intake.jsonl < data/fixtures/claims.jsonl > out/b3/claim.jsonl 2>/dev/null
: > out/b3/fwd.jsonl; : > out/b3/rev.jsonl
./lab run coding --reference data --rejects out/b3/fwd.jsonl < out/b3/claim.jsonl > /dev/null
tac out/b3/claim.jsonl | ./lab run coding --reference data --rejects out/b3/rev.jsonl > /dev/null
for r in fwd rev; do grep -o '"claim_id":"[^"]*","law":"[^"]*"' out/b3/$r.jsonl | sort > out/b3/$r.txt; done
diff out/b3/fwd.txt out/b3/rev.txt
```

Result: ten claims flip. Rejected only in the forward run: `CLM-2026-000138`, `000140`, `000168`, `000194`, `000208`.
Rejected only in the reverse run: `CLM-2026-000025`, `000081`, `000087`, `000116`, `000149`. A correct run gives
the same list in both orders.

Acceptance tests red: `test_cod3_single_release_form`, `test_cod3_validity_follows_date_of_service`,
`test_cod3_result_is_independent_of_claim_order`, `test_p1_conservation`, `test_p2_control_totals`, `test_p3_replay_matches_golden`.
(The ticket's "no visible test fails" refers to `parts/coding/tests`, which has no test that uses two releases.)
