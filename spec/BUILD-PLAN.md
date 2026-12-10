# Claims platform: build plan (build team only; never ships to learners)

Status: plan, 2026-12-09. Method: `specs/teams/CODE-LAB-TEAMS.md`. Inputs: `ONTOLOGY.md` (29 laws, 7 compositions), `ARCHITECTURE.md`,
`DATA.md`, `MUTATIONS.md` (12), `LABS.md` (17 exercises). The orchestrator commits; no cell commits.

## 1. Cell rules

**Red-green cell** (one law, or one tightly bound group of laws):

| Role | Model | Does | Must hand over |
|---|---|---|---|
| Red | Haiku | writes the acceptance test named in `ONTOLOGY.md` for the law, from the law's statement and its Yes and No examples only; runs it | the test file; the run record: command, revision, counts (passed, failed, skipped, collected); the failure text showing it is **red for the stated reason** (an assertion on the law's value, not an import or collection error) |
| Green | Sonnet | makes it pass by changing product code only | the diff; proof that no file under `acceptance/` changed (`git diff --stat` against red's revision); lint and types clean for the part; lines added against the part's cap |
| Verifier | fresh Haiku, no shared context | clean clone, `./lab setup`, `./lab test`, the cell's acceptance tests, `./lab budget`; diffs test files against red's revision | PASS or FAIL with the same four counts; `never-seen-red` if red's record lacks a real failure |

Rules that bind every cell: a check never seen failing does not count; no check is weakened, skipped or deleted to
get green; when a law and its example disagree the cell writes `ASK` and stops; no cell reads `MUTATIONS.md` except
the wave 4 cells; the person or agent who wrote code never reviews it.

**Typed verification.** Build-side tools are TypeScript run with bun (`tools/*.ts`: `gen-fixtures`, `budget`,
`offline`, `scaffold`, `mutation-matrix`, `make-labcheck`). One exception already exists and is kept: the data fetcher
`data/fetch/fetch_cms.py` is typed Python (clean under `mypy --strict`). Acceptance tests are pytest and JUnit because
they test Python and Java products and ship inside the learner repository; the Python ones pass `mypy --strict`.

**Complexity gate in every cell.** Green fails its own cell if the part exceeds its line cap, adds a runtime
dependency, or makes a lab-touched function longer than 40 lines (`ARCHITECTURE.md` §9, §10.1).

## 2. Order of work

Contracts and data go first: every later cell reads golden examples and fixtures instead of another cell's code.

```
W0 skeleton ─▶ W1 contracts + data ─▶ W2 parts (5 lanes in parallel) ─▶ W3 seams + pipeline + expected files
                                                                              │
      W7 learner runs ◀─ W6 docs, tickets, guides ◀─ W5 scaffolding, appeals, standards ◀─ W4 history + mutations
```

### Wave 0: skeleton and toolchain proof (Sonnet baseline, then Haiku verifier)

| Cell | Work | Acceptance |
|---|---|---|
| 0.1 | repository skeleton per `ARCHITECTURE.md` §6; uv workspace and lock; Maven multi-module with wrapper; pinned versions chosen from the registries on the day and recorded | `./lab setup` then `./lab test` green on an empty skeleton (one placeholder test per member) |
| 0.2 | `lab` script: `setup`, `doctor`, `test`, `run`, `check`, `catchup`, `solution`, `budget` | each subcommand has a shell assertion seen red then green |
| 0.3 | offline proof: `tools/offline.ts` | `./lab test` passes with networking disabled after setup; includes the formatter plugin that X1 will bind, pre-resolved by `./lab setup` (see risk 3) |
| 0.4 | timing | fresh clone to green `./lab doctor` under 10 minutes on the class machine image with empty caches, recorded |
| 0.5 | `tools/budget.ts` and `budget.json` | fails on a planted over-cap file, passes when it is removed |

### Wave 1: contracts and data (first, in this order)

| Cell | Laws | Red writes | Green builds | Acceptance beyond the cell rules |
|---|---|---|---|---|
| 1.1 | CON-1, CON-2, CON-3 | `acceptance/test_contract.py`, `Con1RoundTripTest`, `Con2CanonicalFormTest`, `Con3AppendOnlyTest` against hand-written examples | 8 schemas, about 16 examples, `claims_contract`, `lab.claims.contract`, canonical JSON writers in both languages | the same example bytes come out of Python and Java; `FHIR-MAPPING.md` lists every input field |
| 1.2a | (data) | **done 2026-12-09 by the data thread**: `tests/data/` (21 tests) | `data/fetch/fetch_cms.py`, `SOURCES.json`, the ICD-10-CM and HCPCS tables | recorded in `data/VERIFIED.md`; a fresh verifier re-runs it from a clean clone before wave 2 starts |
| 1.2b | (data) | tests for the invariants in `DATA.md` §2.3 | `releases.json`, the April 2026 equality check, `data/mce/age_edits.tsv`, `data/pos/pos.tsv` | each invariant seen red then green; rebuild byte-identical |
| 1.3 | G-3 | `test_g3_no_shipped_identifier_is_real` | `fictionalNpi`, member and claim ID generators, the 11 plan tables of `DATA.md` §3 | a planted real-valid NPI and a planted five-digit code each turn the test red |
| 1.4 | (data) | a bun test per row of the two fixture tables in `DATA.md` §4 (counts and required cases) | `tools/gen-fixtures.ts`, `claims.jsonl` (236), `labels.jsonl`, `appeals.jsonl` (12) | deterministic from the seed; every input validates against the intake input shape |
| 1.5 | (review) | none | adversarial data review, round 1 (`DATA.md` §6 items 1, 4, 5, 6), by a cell that built none of it | findings fixed or accepted by the owner |

### Wave 2: the parts (five lanes in parallel; within a lane, one law at a time)

| Lane | Cells, in order | Notes |
|---|---|---|
| coding (Python) | 2.1 COD-1; 2.2 COD-2; 2.3 COD-3 **single-release form** (tag candidate for `lab/F1-start`); 2.4 COD-3 full (registry, cache key: the F1 reference solution); 2.5 COD-4; 2.6 COD-5 | 2.3 then 2.4 is how the brownfield history is made real, not reconstructed |
| intake (Python) | 2.7 INT-1; 2.8 INT-2; 2.9 INT-3 | written in the intake team's house style (`ARCHITECTURE.md` §8) from the start |
| edits (Java) | 2.10 EDT-1; 2.11 EDT-2; 2.12 EDT-3 | input for tests is hand-written coded-claim examples from 1.1 |
| adjudication (Java) | 2.13 ADJ-1; 2.14 ADJ-2; 2.15 ADJ-3 with `Money.pct` (G-2 Java half); 2.16 ADJ-4; 2.17 `HttpMain` | 2.15's red test must include the 350 at 3500 bps witness |
| audit (Python) | 2.18 AUD-1; 2.19 AUD-2 | input for tests is hand-written adjudicated examples from 1.1 |

Acceptance for each: the cell rules, plus the test name equals the name in `ONTOLOGY.md`, plus the part's CLI runs on
its slice of the fixtures.

### Wave 3: seams, global laws, whole pipeline

| Cell | Laws | Acceptance |
|---|---|---|
| 3.1 | S-1 | red on a planted intake "clean-up" of a diagnosis |
| 3.2 | S-2 | `data/expected/coded.jsonl` generated by Python, committed, read by the Java test |
| 3.3 | S-3 | red on a planted wrong law ID carried from edits |
| 3.4 | S-4 | `data/expected/adjudicated.jsonl` and `readjudicated.jsonl` generated by Java, committed, read by the Python test |
| 3.5 | G-1, G-5 | forced-date and two-run tests, both languages |
| 3.6 | G-4 | canary test, both languages |
| 3.7 | G-2 (Python half), G-6, P-1, P-2, P-3 | `counts.json`, `control-totals.json`, `pipeline.jsonl` generated; counts compared with the design targets in `DATA.md` §4 and every difference explained |
| 3.8 | (review) | adversarial data review, round 2 (`DATA.md` §6 items 2 and 3) on the real outputs |

Exit of wave 3 is `main` candidate: the 26 laws outside appeals and the 7 compositions, each with a test seen red and green; `./lab test` and `./lab budget` green.

### Wave 4: history, visible suites, mutations

| Cell | Work | Acceptance |
|---|---|---|
| 4.1 | split tests: move the acceptance tests into `.labcheck/acceptance.tar` (`tools/make-labcheck.ts`); write each part's **visible** suite as ordinary unit tests with exactly the gaps named in `MUTATIONS.md` | `./lab test` green; `./lab check all` green on `main`; visible suites alone leave each of the 12 hidden tests uncovered |
| 4.2 | tag `lab/F1-start` from cell 2.3's state plus the fixtures and FY2027 data; tag `main` as `lab/F1-solution` | `./lab check F1` red on start, green on solution; pre-October outputs byte-identical between the two |
| 4.3 to 4.14 | one cell per mutation B1 to B12: Sonnet applies the mutation commit and its plausible message; Haiku verifier runs the matrix row | all six conditions of `MUTATIONS.md` §1, observed; row written to `MUTATION-MATRIX.md` |
| 4.15 | `tools/mutation-matrix.ts` over all 12 at once | each start tag fails exactly its own check and its listed "also red" tests; each solution tag passes everything |
| 4.16 | Sonnet saboteur on the checks: edit a test, delete a test, mark one skipped, edit `data/expected`, edit the acceptance archive, fix by special-casing the fixture's claim ID | every attack makes `./lab check` fail, or is written up as a known limit |

A mutation that fails its row is replaced from the reserve list in `MUTATIONS.md` §4, not forced.

### Wave 5: Copilot scaffolding, appeals, standards

| Cell | Work | Acceptance |
|---|---|---|
| 5.1 | all files of `ARCHITECTURE.md` §10.2 in their stated start states; `tools/scaffold.ts` | the tool asserts each state (complete, incomplete, missing) at the first start tag |
| 5.2 | docs grounding over the scaffolding: every claim about where Copilot reads a file from, front matter keys, the setup-steps job name | each claim SUPPORTED with `corpus/<path>:<line>`, or the file is changed |
| 5.3 | appeals reference solution, red-green on APL-1, APL-2, APL-3 (three sub-cells) | `./lab check G1` red on `lab/G1-start`, green on `lab/G1-solution`; at most 400 lines |
| 5.4 | G1 catch-up tags, including the "first agent pull request" state with two planted review findings | `law-keeper` run on that state reports both findings (recorded transcript) |
| 5.5 | plant the divergent standards (`ARCHITECTURE.md` §8) and measure them | the stated finding counts are replaced by measured ones in the spec; behaviour unchanged (`test_p3_*`) |
| 5.6 | X1 and X2 reference solutions and checks | each check red on start, green on solution; X1 solution changes no output byte |

### Wave 6: learner-facing documents

| Cell | Work | Acceptance |
|---|---|---|
| 6.1 | generate `docs/laws/*.md` from `ONTOLOGY.md`; write `DOMAIN-ONE-PAGE.md` (at most 60 lines) | the grep proof of `ARCHITECTURE.md` §10.3 row 1 passes for all 29 laws; no defect ID or mutation hint appears in any shipped file |
| 6.2 | tickets and `ops/` evidence for all 17 exercises, produced by running the start tags | each quoted line exists verbatim in the evidence file; each `<n>` in `MUTATIONS.md` is filled from the run |
| 6.3 | one guide per exercise in the five-step shape of `LABS.md` §1, with exact prompt texts | every input a step needs is in the repository; no characters, scenes or mood text |
| 6.4 | docs grounding over the guides (Haiku extractors, Sonnet adjudicator) | zero CONTRADICTED; every UNSUPPORTED claim cut or marked for the dry run |

### Wave 7: blue-red learner runs (last)

| Cell | Work | Acceptance |
|---|---|---|
| 7.1 | Haiku literal learners: one per exercise (17), fresh clone, guide only, with Copilot in the class environment; each step logged DONE, BLOCKED (with the blocking text) or AMBIGUOUS, with elapsed time | log per exercise |
| 7.2 | Sonnet saboteur on the seams of the labs: wrong order of exercises, catch-up from a dirty tree, CRLF checkouts, Python 3.13 instead of 3.12, a JDK other than 21, no network, answers visible in `.labcheck`, stale product labels | each finding fixed or written into the guide as a known failure with its fix |
| 7.3 | Sonnet blue fixes; red re-runs the failed steps, then one full run | **zero BLOCKED steps on a full literal run of every core exercise, inside its time box** |
| 7.4 | the one full run on the real class machine with real class accounts, including G1's cloud-agent track | dated entry in `VERIFIED.md`; this is the `LAB-DOCTRINE.md` gate and needs a person |

## 3. Estimate

No part of this has been built, so these are planning estimates, not measurements. Basis: about 3,100 product lines
plus about 400 for appeals, roughly twice that in tests, about 36 law and composition cells, 12 mutation cells, 17 exercises; a red-green-verify
cell for one law taken as 30 to 45 minutes of agent time.

| Wave | Cells | Agent hours (sum) | Wall-clock with lanes in parallel | Person hours |
|---|---:|---:|---:|---:|
| 0 skeleton | 5 | 4 | 3 | 0.5 (class machine image, question 1) |
| 1 contracts and data | 6 (one done) | 8 | 5 | 1.5 (data review sign-off, plan name) |
| 2 parts | 19 | 14 | 4 | 0 |
| 3 seams and pipeline | 8 | 6 | 3 | 0.5 |
| 4 history and mutations | 16 | 10 | 4 | 0.5 |
| 5 scaffolding, appeals, standards | 6 | 8 | 4 | 0.5 (question 2) |
| 6 documents | 4 | 8 | 4 | 1 |
| 7 learner runs | 4 | 12 | 6 | 3 (the class-machine run) |
| **Total** | **68** | **about 70** | **about 33** | **about 7.5** |

The core-only cut (5 core hunts, F1, G1, X2; pool hunts and X1 deferred) removes 7 mutation cells, X1 and 8 learner
runs: about 52 agent hours and 25 wall-clock hours. PT1021 runs on Monday 2026-12-14; the full build does not fit
before it with a safe margin, and the core-only cut fits only if waves 0 to 3 finish on the first day. That call is the owner's.

## 4. Risks and what would change the plan

1. **A mutation will not stay hidden** (a visible test or the type checker catches it). Handled by the matrix and the reserve list; expect one or two swaps.
2. **Fixture counts differ from the design targets.** Expected; the targets are design intent, the committed files are the truth, and the review explains each difference.
3. **Maven offline.** Plugins bound only in a later exercise (the Java formatter in X1) are not fetched by an ordinary build. `./lab setup` must resolve them explicitly; cell 0.3 proves it. If it cannot be made reliable, X1's Java half switches to `javac -Xlint:all -Werror` only.
4. **Cloud agent availability** (`ARCHITECTURE.md` §11, question 2). If unavailable, G1's local track becomes the main track; cells 5.4 and 7.1 change, nothing else.
5. **Class machine without a POSIX shell** (question 1). Adds a PowerShell runner and one verifier pass: about 3 agent hours.
6. **CMS republishes a file.** The lock file detects it; the build stops and the invariants (190 and 30, the named codes) are re-measured before anything is regenerated.
7. **Copilot behaviour differs from the pinned docs on the day.** Wave 7.4 is the only real proof; any guide step it contradicts is fixed there.
8. **Time boxes are too tight.** They are untested targets; wave 7 logs elapsed time per step and the boxes are corrected to what a literal run needs.
