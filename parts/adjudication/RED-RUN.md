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

## Post-rulings (spec/WAVE2-RULINGS.md a25a69b)

The ASK list above is answered by the rulings. Where it conflicts with this section, this section wins.

### Command

```
./mvnw -o -B -pl parts/adjudication -am verify -Dsurefire.failIfNoSpecifiedTests=false
```

### Revision

- Run at `65daa47`. The working tree then had no uncommitted changes under `parts/adjudication`, so the run is at that
  commit's test sources. Later snapshot commits (`fbf2b7c`) carry the same files; nothing under `src/main` changed.

### Counts (module `parts/adjudication`)

collected 11, passed 2, failed 9, errors 0, skipped 0. The reactor's `libs/contract-java` ran 4 tests, all passed.

Passed: `VersionTest.exposesVersion` (skeleton) and `G2MoneyTest.pctRoundsHalfUpInIntegerArithmetic` (see G-2 below).

### Reasons (each failure is an assertion, not a compile or collection error)

Every red test stops at its first assertion, which checks that the ruled entry point exists. The value assertions behind
each one have not run, because no product code exists. Compile is clean.

- `Adj1TimelyFilingTest.anniversaryDayIsTimelyNextDayIsLate`: `AssertionFailedError: lab.claims.adjudication.AdjudicationCli does not exist yet`. Next values: timely at DOS 2025-11-03, received 2026-11-03 (no PLAN-129); late case DOS 2025-11-03, received 2026-11-04 (PLAN-129, law ADJ-1; R-35 adds allowed 0, one PLAN adjustment of 18500, denial law ADJ-1).
- `Adj2PricingTest.rateClassComesFromTheTable`: same reason. Next values: POS 11 allowed 18500, POS 22 allowed 11200, POS 10 allowed 18500, POS 98 denied PLAN-130 under ADJ-2.
- `Adj3BenefitsTest.memberShareIsMembGroupOnly`: same reason. Next values: allowed 18500, paid 14800, PLAN-145 1500 with law ADJ-2 (R-19), MEMB-202 3700 with law ADJ-3, member share 3700 (not 5200); R-20 golden case (billed 18500): no PLAN-145, exactly one adjustment.
- `Adj3BenefitsTest.g2HalfCentWitnessRoundsHalfUp`: same reason. Next values: member ZZM000000017, both NPIs 1900000044 (out), 350 billed, MEMB 123 (G-2 Yes: 350 × 3500 / 10000 = 122.5 rounds half up to 123), paid 227. Source: R-22, `data/plan/benefits.csv:4`, `members.jsonl:17`.
- `Adj3BenefitsTest.networkComesFromTheRenderingNpi` (new, R-21): same reason. Next values: billing 1900000010 with rendering 1900000044, MEMB 123; billing 1900000044 with rendering 1900000010, MEMB 70 (350 × 2000 / 10000 exact).
- `Adj3BenefitsTest.deductibleIsUsedUpAcrossTheLinesOfOneClaim` (new, R-22): same reason. Next values: member ZZM000000009 (QF-PLUS out, deductible 50000, met 25000); line 1 MEMB-201 18500, no MEMB-202, paid 0; line 2 MEMB-201 6500, MEMB-202 3600, paid 8400. Source: `members.jsonl:9`, `benefits.csv` QF-PLUS out row.
- `Adj4EligibilityTest.coverageAndDeathAreJudgedOnDateOfService`: same reason. Next values (R-23, real members, `members.jsonl:13` and `:16`): ZZM000000016 on 2026-05-31 no PLAN-131 and paid above 0; ZZM000000013 on 2026-03-15 no PLAN-131 and no denial (paid not asserted; deductible takes the line); ZZM000000013 on 2026-03-16 PLAN-131 under ADJ-4, paid 0; ZZM000000016 on 2026-06-01 PLAN-131 under ADJ-4, paid 0.
- `AdjudicationCliSmokeTest.runsOnItsFixtureSliceAndExitsZero`: `AssertionFailedError: lab.claims.adjudication.AdjudicationCli does not exist yet`. Next values (R-18, R-39): exit 0; stdout line 1 equals `contracts/examples/adjudicated-claim.01.json`, line 2 equals `adjudicated-claim.02.json`.
- `HttpMainSmokeTest.startsOnAFreePortAndAnswersOneRequest`: `AssertionFailedError: lab.claims.adjudication.HttpMain does not exist yet`. Next values: `HttpMain.start(Path, int)` on port 0, POST `/v1/adjudicate` answers 200 with `adjudicated-claim.01.json`.

### G-2 (G2MoneyTest): can it fail?

Yes. It was not run against a planted fault in the repository, because the brief forbids product changes. Instead, a
mutant `Money` in the scratchpad (`/tmp/claude-0/s/049810690580/scratchpad/g2-mutant`) truncates instead of rounding
half up. Against that mutant the test fails: `G-2 Yes: 350 cents at 3500 bps is 122.5, which rounds half up to 123 ==>
expected: <123> but was: <122>`. Against the real `libs/contract-java` `Money` it passes, because G-2 already holds there.
So the G-2 check is not never-seen-red; it is green on the real code, and its red-capable witness is shown above.
The red G-2 check in the module is `Adj3BenefitsTest.g2HalfCentWitnessRoundsHalfUp`.

### Rulings applied

R-1 (CLI flags), R-18 (seams), R-19 (PLAN-145 law ADJ-2), R-20 (zero-amount omitted), R-21 (rendering NPI selects
network), R-22 (per-network deductible use across lines), R-23 (ADJ-4 real members), R-24 (boundaries, unchanged),
R-35 (denied-line shape in the ADJ-1 late case), R-39 (smoke oracles against the goldens). `AdjSupport.tempPlan` and
`realMembers` are removed, since no test uses a temp plan directory now.

### Conflicts and ASKs

No ruling conflicted with a test or data row. Two points to note for the verifier, and no ASK is needed:

1. R-23: ZZM000000013 on its date of death is payable, but its deductible takes the whole allowed amount, so it pays 0.
   The test asserts "not denied" and does not assert paid above 0, as the ruling says.
2. The golden `adjudicated-claim.02.json` denies both lines under EDT-3 with PLAN adjustments equal to billed. This
   matches R-35 and the S-3 seam; the CLI smoke compares to it exactly.

## Green run

Command: `./mvnw -o -q -pl parts/adjudication -am verify` (the full reactor was not needed; `-am` also builds `libs/contract-java`).

Revision: red `8f262ee`; built on HEAD `cdb3e7d` (the working tree holds the product files under `parts/adjudication/src/main`; no test, spec, data or contract file was edited by this lane).

Counts (module `parts/adjudication`): collected 11, passed 11, failed 0, errors 0, skipped 0. `libs/contract-java`: 4 of 4 passed.

Other checks: `sh libs/xlang-check/check.sh` passes (16 of 16 examples byte-equal, G-2 checks ok).

Budget (`bun tools/budget.ts`): `parts/adjudication 385 / 750`; total `1534 / 5000`; no function over 40 lines.

Files (six classes, as in ARCHITECTURE §6 plus the skeleton `Version`): `AdjudicationCli` (R-1, R-18, line order of R-35), `HttpMain` (R-18, localhost only),
`TimelyFiling` (ADJ-1), `Pricing` (ADJ-2, R-19, R-20), `Benefits` (ADJ-3, R-21, R-22), `Eligibility` (ADJ-4, R-23). Each law has its ID in the Javadoc of the method that enforces it.

No ASK: no law conflicted with a test.

## Verifier follow-up (ddaf0f0 verifier finding: wildcard bind not caught)

### Loopback check (item 1)

- `HttpMainSmokeTest` now asserts `server.getAddress().getAddress().isLoopbackAddress()` before the request, citing
  ARCHITECTURE §4 ("binds only to loopback").
- Planted fault: `HttpMain.java` line 17 changed from `InetAddress.getLoopbackAddress()` to `InetAddress.getByName("0.0.0.0")`.
  Command `./mvnw -o -B -pl parts/adjudication -am verify -Dtest=HttpMainSmokeTest -Dsurefire.failIfNoSpecifiedTests=false`
  gave `AssertionFailedError: ARCHITECTURE §4: HttpMain binds only to loopback, but the server is bound to /0.0.0.0
  ==> expected: <true> but was: <false>`. The body check was never reached.
- Reverted with `git checkout -- parts/adjudication/src/main/java/lab/claims/adjudication/HttpMain.java`; the file matches HEAD.
- Green on the reverted product: `HttpMainSmokeTest` 1 run, 0 failures.

### Trailing-argument check (item 2): not in R-1 scope, so no test

- `HttpMain.main` loops `for (i = 0; i + 1 < args.length; i += 2)`, so an unpaired trailing argument is ignored without an
  error, for example `--plan DIR extra`. An unknown flag exits 2.
- R-1 names the exit codes for the five stage CLIs only (`EditsCli.main`, `AdjudicationCli.main`). `HttpMain` is a server
  with flags from R-18, and R-18 gives no usage-error rule. So no test is added; the gap is ASK 8 below.

### Spec edit

- `spec/ARCHITECTURE.md` §4, HTTP paragraph: one sentence added, "It binds only to the loopback address, never a wildcard."

### Counts

- Full module `./mvnw -o -B -pl parts/adjudication -am verify -Dsurefire.failIfNoSpecifiedTests=false` at `758422b` with the
  test change: contract-java 4 run, 0 failures; adjudication 11 run, 0 failures, 0 errors, 0 skipped.

### ASK 8

- Should `HttpMain.main` exit 2 on an unpaired trailing argument, as R-1 does for the stage CLIs? Owner to rule. Until then,
  the behaviour is untested and the code silently ignores the argument.

## ASK 8 test (HttpMain arguments; WAVE2-RULINGS ruled at 32bb30d)

- New test: `HttpMainArgsTest.unknownFlagAndFlagWithoutValueAreUsageErrorsThatNameTheFlag`. It runs `HttpMain.main` in a
  child JVM (`System.exit` cannot kill the test JVM), so nothing is needed at compile time.
- Case 1, `--plan DIR --bogus 1`: expected exit 2 with `--bogus` on stderr. Red now: the exit code is 2, but
  `HttpMain.main` prints nothing, so the failure is `ASK 8 / R-1: stderr names the unknown flag --bogus; ... ==> expected:
  <true> but was: <false>`.
- Case 2, `--plan DIR --port`: expected exit 2 with `--port` on stderr. Not reached in this run, because case 1 failed first.
  Expected red on the current code: the loop `i + 1 < args.length` skips the unpaired `--port`, so the server starts on 8080
  and never exits. The child is destroyed after 20 seconds and the exit-2 check fails with the "did not exit within 20
  seconds" message. Not observed, because case 1 stops the method first.
- Result: 1 run, 1 failure, 0 errors (`./mvnw -o -B -pl parts/adjudication -am verify -Dtest=HttpMainArgsTest
  -Dsurefire.failIfNoSpecifiedTests=false`). No product code changed; nothing committed.

Follow-up (ASK 8, R-1): `HttpMain.parseArgs` makes an unknown flag, a flag with no value or a non-numeric port exit 2 with the flag named on stderr; `HttpMainArgsTest` passes, module 12 of 12, xlang 16/16, budget `parts/adjudication 407 / 750`.
