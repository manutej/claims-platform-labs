# B12: Control total off by cents

- **Symptom**: the member-responsibility control total is a few cents short. Every line still balances
  (`billed = paid + adjustments`); no single claim looks wrong.
- **Laws**: G-2 and ADJ-3 (`spec/ONTOLOGY.md`, sections G-2 and ADJ-3). Coinsurance is `Money.pct(rest, bps)`, integer
  cents, rounded half up. No float or double ever holds an amount.
- **Scope**: adjudication stage (Java), one function.

## Evidence (real run of `./lab run pipeline` on `data/fixtures/claims.jsonl`, 215 claims)

Sum of `MEMB` adjustments over the batch: 489196 cents now, 489226 expected. 30 of the payable lines differ by exactly
one cent, always one cent less member share and one cent more paid. Sample lines:

| Claim | Line | Code | Member share now | Member share expected |
|---|---:|---|---:|---:|
| CLM-2026-000007 | 1 | G0008 | 209 | 210 |
| CLM-2026-000012 | 1 | E0100 | 647 | 648 |
| CLM-2026-000043 | 2 | A4550 | 636 | 637 |
| CLM-2026-000057 | 2 | ZZ100 | 265 | 266 |

Tests red: `Adj3BenefitsTest.g2HalfCentWitnessRoundsHalfUp:85` (`expected: <123> but was: <122>`),
`Adj3BenefitsTest.networkComesFromTheRenderingNpi:101` (same values), `test_p2_control_totals`,
`test_p3_replay_matches_golden`. `G2MoneyTest` is green: it tests `Money.pct`, which is not the function that broke.
