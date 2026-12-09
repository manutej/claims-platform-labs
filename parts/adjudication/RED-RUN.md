# adjudication: Wave 2 red run (ADJ-1..4, G-2 Java half, HttpMain, AdjudicationCli)

## Command

```
./mvnw -o -B -pl parts/adjudication -am test -Dsurefire.failIfNoSpecifiedTests=false
```

`-am` is needed: without it, offline Maven cannot resolve `lab.claims:contract-java:0.1.0`, which is not in the local
repository. The reactor also runs `libs/contract-java`: 4 tests, all passed.

## Revision

- HEAD at run time: `6be8d93` (on `claude/determined-newton-3ewk3f`). Commits `249a80e` and `6be8d93` swept in
  copies of these test files written by this cell; the content is the same apart from the one edit below.
- Working tree, uncommitted: `AdjudicationCliSmokeTest.java` changed `assertEquals(true, finished, ...)` to
  `assertTrue(finished, ...)` and dropped an unused import. Nothing else differs from HEAD in `parts/adjudication`.
- Nothing under `src/main` was written. No product code exists yet, so `Version.java` is still the skeleton stub.

## Counts (module `parts/adjudication`)

collected 9, passed 2, failed 7, errors 0, skipped 0

Passed: `VersionTest.exposesVersion` (skeleton), `G2MoneyTest.pctRoundsHalfUpInIntegerArithmetic` (see note G-2).

## Failures (one line per red test)

Every failure is an assertion that the entry point exists. No test hit a compile or collection error.

- `Adj1TimelyFilingTest.anniversaryDayIsTimelyNextDayIsLate`: `AssertionFailedError: lab.claims.adjudication.Adjudicator does not exist yet`
- `Adj2PricingTest.rateClassComesFromTheTable`: `AssertionFailedError: lab.claims.adjudication.Adjudicator does not exist yet`
- `Adj3BenefitsTest.memberShareIsMembGroupOnly`: `AssertionFailedError: lab.claims.adjudication.Adjudicator does not exist yet`
- `Adj3BenefitsTest.g2HalfCentWitnessRoundsHalfUp` (350 cents at 3500 bps, expect 123): `AssertionFailedError: lab.claims.adjudication.Adjudicator does not exist yet`
- `Adj4EligibilityTest.coverageAndDeathAreJudgedOnDateOfService`: `AssertionFailedError: lab.claims.adjudication.Adjudicator does not exist yet`
- `HttpMainSmokeTest.startsOnAFreePortAndAnswersOneRequest`: `AssertionFailedError: lab.claims.adjudication.HttpMain does not exist yet`
- `AdjudicationCliSmokeTest.runsOnItsFixtureSliceAndExitsZero`: `AssertionFailedError: lab.claims.adjudication.AdjudicationCli does not exist yet`

The value assertions behind these checks have not run yet. They become the real red once the entry points exist.

## Test-side seams (the spec does not name them; the green cell must provide these)

Declared in the header of `src/test/java/lab/claims/adjudication/AdjSupport.java`, the same pattern as `contract-java`'s
`ContractTestSupport`:

- `lab.claims.adjudication.Adjudicator.adjudicate(String planDir, String editedClaimJson) -> String` returns one
  adjudicated-claim JSON record. The CLI and `HttpMain` both call it (ARCHITECTURE §4).
- `lab.claims.adjudication.HttpMain.start(String planDir, int port) -> com.sun.net.httpserver.HttpServer`
- `lab.claims.adjudication.AdjudicationCli`: `main` with `--plan <dir>`, JSONL on stdin and stdout, run in a child JVM.

## Note: G-2 Java half

`G2MoneyTest.pctRoundsHalfUpInIntegerArithmetic` is green on arrival, not red. `Money.pct` already exists in
`libs/contract-java` and implements G-2. The test pins its arithmetic at the boundary: 350 at 3500 bps gives 123, and
1013 at 2000 bps gives 203. Verifier: this is a green check and needs no red record. The G-2 red that matters for
ADJ-3 is `Adj3BenefitsTest.g2HalfCentWitnessRoundsHalfUp`, where 123 is derived by hand as 350 × 3500 / 10000 = 122.5,
rounded half up.

## Data notes (not ASKs: data facts the tests avoid)

- `data/plan/members.jsonl` has `ZZM000000042` with `coverage_end` null. The ADJ-4 example says `2026-12-31`. The ADJ-4
  test uses the example value in a temp plan directory.
- `ZZM000000077` (the ADJ-4 No example) is not in `members.jsonl`, which has 001 to 040. The temp plan directory adds it.
- The G-2 witness uses hand-written `ZZM000000041` (absent from the file) with `deductible_met_cents` 100000 and
  out-of-network NPI `1900000044` (`providers.jsonl`, network `out`).
- The CLI fixture slice is the two golden `contracts/examples/edited-claim.0{1,2}.json` records, because no pipeline
  `edited.jsonl` exists yet.

## ASK list (for the owner or orchestrator; each ASK is asserted neither way, or with the one reading the spec supports)

1. **Entry-point seams.** The spec does not name the adjudication entry points. The test-side seams above are my
   proposal, mirroring the contract lane. Confirm or change them before green. Changing them means changing
   `AdjSupport.java` in the same commit.
2. **Law ID on the PLAN-145 adjustment.** ADJ-3 says `billed - allowed` is a PLAN group adjustment. `reason_codes.csv`
   maps PLAN-145 to law ADJ-2. The tests assert group PLAN, reason PLAN-145 and amount 1500, and assert no law.
3. **Zero-amount PLAN adjustment.** The golden `adjudicated-claim.01.json` (billed 18500 = allowed 18500) has no PLAN
   entry at all, so the adjustment is omitted rather than written with amount 0. `HttpMainSmokeTest` compares the whole
   record against that golden, so it will go red if the product writes a zero PLAN entry. Owner to rule: omit zero
   adjustments, or write them.
4. **Network selects the benefit row.** Billing or rendering NPI (DATA.md 7.11 item 1). The tests use NPIs in one
   network only, so no test depends on the answer.
5. **Deductible met per network.** `members.jsonl` has one `deductible_met_cents` per member, but `benefits.csv` gives a
   separate out-of-network deductible (100000). The witness hand-writes a member with 100000. The spec does not say how
   the met amount is tracked per network. Owner to rule.
6. **ADJ-4 example versus data.** The example's coverage end for `ZZM000000042` and the absent `ZZM000000077` (see Data
   notes). The owner decides whether `members.jsonl` or the example changes. Until then the test writes the example
   values to a temp directory.
7. **Boundary cases from law statements, not examples.** Two assertions have no Yes or No example and come from the law
   statement only: the 29 February anniversary (ADJ-1) and DOS after `coverage_end` (ADJ-4). Flagged so the verifier
   knows they are not example-backed.
