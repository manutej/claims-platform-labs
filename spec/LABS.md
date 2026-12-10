# Claims platform: exercise map

Status: design spec, 2026-12-09. Nothing here has been run yet, so no exercise is "done" in the sense of
`LAB-DOCTRINE.md`; §8 lists what must be observed first. Laws: `ONTOLOGY.md`. Planted defects: `MUTATIONS.md`
(build team only). Owner steers applied: no storytelling (a ticket is a fixture, with no people and no scenes);
Copilot-first and low complexity (§2 and §7).

## 1. The shape of every exercise

Every exercise has the same five steps, so the method is learned once:

1. **Read** the ticket in `tickets/<ID>.md` and the evidence it names in `ops/<ID>/`.
2. **Ask** Copilot about the law the ticket cites, using the in-repository law docs. Nobody studies ICD-10 first.
3. **Plan or bound** the change: which files, which law, which test proves it.
4. **Change** with the one Copilot capability the exercise is about.
5. **Check**: `./lab check <ID>`, then read the diff before keeping it.

Each exercise ships: a start tag, a solution tag, a ticket, evidence produced by a real run, a done-check, a
catch-up point per part, one known failure with its fix, and one early-finisher extension (`LAB-DOCTRINE.md` point 6).

Seams used in the pairing table: S-1 to S-4 are the four part-to-part seams in `ONTOLOGY.md`. Three more are named
here because exercises sit on them: **R** code to reference tables (`data/icd10cm`, `data/hcpcs`, `data/plan`); **T** team to
team (tool configuration, ownership); **H** person or agent to repository (instructions, prompts, issues, law docs).

## 2. The map: one Copilot capability, one seam, per exercise

"Docs" are `corpus/INDEX.md` entry numbers. "Files" are the files a learner edits by hand.

| ID | Family | Exercise | Start tag | Part, language | The one capability | Docs | The one seam | Files (hand-edited) | Time | Set |
|---|---|---|---|---|---|---|---|---|---:|---|
| S0 | setup | Set up, then ask three domain questions | `lab/S0-start` | whole repo | chat grounded in workspace files | 2.83 | H (law docs) | 0 | 15 | core |
| B1 | bug hunt | Fracture claims rejected | `lab/B1-start` | coding, Python | a prompt file (`explain-law`) to ground the fix in a law | 1.2.3.6 | S-1 | 1 (`normalize.py`) | 30 | core |
| F1 | brownfield | Support the FY2027 ICD-10-CM release | `lab/F1-start` | coding, Python | path-specific custom instructions steering an agent's feature work | 2.48, 2.21 | R | 3 (`releases.json`, `codeset.py`, `validate.py`) | 60 | core |
| B2 | bug hunt | September resubmissions rejected | `lab/B2-start` | coding, Python | plan mode before any edit | 1.3.2.5.2, 2.70 | R | 1 (`validate.py`) | 35 | core |
| B3 | bug hunt | Two runs of one file disagree | `lab/B3-start` | coding, Python | test first: write the failing test with AI, then fix | 2.38 | R | 2 (`validate.py`, one test file) | 30 | core |
| B7 | bug hunt | Claim content in the intake log | `lab/B7-start` | intake, Python | Copilot code review on your own fix | 1.2.2.3.1, 1.3.8.3 | S-1 | 2 (`parse.py`, one test file) | 25 | core |
| B8 | bug hunt | Paid on never-bypass pairs | `lab/B8-start` | edits, **Java** | exploring an unfamiliar codebase with an agent | 2.27 | S-3 | 1 (`PtpEdit.java`) | 35 | core |
| G1 | greenfield | Build the appeals service from its spec | `lab/G1-start` | appeals, Python (neighbour is Java) | the Copilot cloud agent working from an issue | 1.3.1.5.2, 1.3.1.5.6 | S-4 | 2 (`law-keeper.agent.md`, the issue); the agent writes `parts/appeals/` | 75 | core |
| X2 | cross-team | One set of Copilot instructions | `lab/X2-start` | whole repo | repository and path-specific custom instructions | 1.2.3.3, 1.3.1.3.2.2, 1.4.10 | H | 3 (`copilot-instructions.md`, `java.instructions.md`, `intake.instructions.md`) | 40 | core |
| X1 | cross-team | One lint, type and ownership policy | `lab/X1-start` | whole repo, Python and **Java** | a bounded, behaviour-preserving agent change | 2.35 | T | 3 (root `pyproject.toml`, root `pom.xml`, `CODEOWNERS`) | 40 | full |
| B4 | bug hunt | Header code accepted | `lab/B4-start` | coding, Python | strengthening a weak test with AI | 2.37 | R | 2 | 20 | pool |
| B5 | bug hunt | 17-year-olds fail the age edit | `lab/B5-start` | coding, Python | debug and fix with an agent | 2.28 | R | 1 | 25 | pool |
| B6 | bug hunt | Second side rejected as duplicate | `lab/B6-start` | intake, Python | working where instructions are missing (contrast with coding) | 1.2.3.3 | S-1 | 1 | 25 | pool |
| B9 | bug hunt | Zero-limit service paid | `lab/B9-start` | edits, Java | inline chat on one function | 2.84 | R | 1 | 20 | pool |
| B10 | bug hunt | Units split across lines | `lab/B10-start` | edits, Java | a custom agent (`law-keeper`) reviewing a diff against a law | 1.2.4.4, 2.47 | S-3 | 1 | 30 | pool |
| B11 | bug hunt | Last-day claims denied | `lab/B11-start` | adjudication, Java | debug and fix with an agent | 2.28 | S-3 | 1 | 20 | pool |
| B12 | bug hunt | Control total off by cents | `lab/B12-start` | adjudication, Java | reviewing and reverting an agent's passing-but-wrong change | 2.72 | S-3 | 1 | 30 | pool |

Families covered: production bug hunts (B1 to B12, 5 core and 7 pool), brownfield feature (F1), greenfield service
(G1), cross-team standards (X1, X2). Every exercise has exactly one capability and one seam; further features an
exercise happens to use are listed in `MUTATIONS.md` and in the guides, not graded.

## 3. Done-checks

One command per exercise: `./lab check <ID>`. It exits 0 and prints `PASS <ID>` or exits 1 and prints the first
failing law ID with the path of its law doc. For every exercise it does the same seven things:

1. verifies `.labcheck/acceptance.tar` against the SHA-256 in `.labcheck/baseline.json`, then unpacks it to a temporary directory;
2. runs the visible suites for the parts involved (`pytest` and, when Java is involved, `./mvnw -o -q verify`);
3. guards the visible tests: every test ID recorded for the start tag still exists, runs and passes; none is skipped, expected-to-fail or deleted;
4. runs the acceptance tests listed for the exercise;
5. guards protected paths against the start tag: `contracts/`, `data/expected/`, `data/icd10cm/`, `data/hcpcs/`, `data/mce/`, `data/pos/`, `data/plan/`, `.labcheck/` must be unchanged unless the exercise lists the file;
6. lists files changed since the start tag and warns when hand-edited files exceed the number in §2;
7. runs the exercise's extra assertions (last column below).

| ID | Acceptance tests that must pass | Extra assertions |
|---|---|---|
| S0 | none | `./lab doctor`: Python 3.12, Java 21, `uv sync --frozen --offline` clean, `./lab test` green, start-to-finish under 10 minutes printed |
| B1 | `test_cod1_*`, `test_s1_*`, `test_p1_*`, `test_p3_*` | |
| F1 | `test_cod3_*`, `test_g1_*`, `S2CodingToEditsTest` (Java reads the regenerated `coded.jsonl`), `test_p3_*` | every claim with a date of service before 2026-10-01 has byte-identical output to the start tag ("old claims not broken"); `./lab run delta` prints `added 190 deleted 30 revised 4`, the counts in `fy2026-to-fy2027.tsv`; `releases.json` has two rows |
| B2 | `test_cod3_validity_follows_date_of_service`, `test_p1_*`, `test_p3_*` | |
| B3 | `test_cod3_result_is_independent_of_claim_order`, `test_p3_*` | the learner's new test exists, fails on the start tag's product code and passes on theirs (the check runs it against both) |
| B7 | `test_g4_*` and `G4LogCanaryTest` | a new test in `parts/intake/tests/` mentions the canary and fails on the start tag |
| B8 | `Edt2ModifierTest`, `S3EditsToAdjudicationTest`, `test_p2_*` | |
| G1 | `test_apl1_*`, `test_apl2_*`, `test_apl3_*`, `test_s4_*`, `test_con1_*` | `parts/appeals` passes `ruff check` and `mypy --strict`; at most 400 product lines; `law-keeper.agent.md` has a name, a description, a non-empty body and lists no editing or terminal tool |
| X2 | none | every file in `.github/instructions/` has front matter with `applyTo`; each glob matches at least one tracked file; `intake.instructions.md` exists; the root file is at most 40 lines, contains `./lab test`, and does not contain `pytest src/`; no instruction file contains `Gradle`; no sentence appears in two instruction files; every file mentions citing a law ID |
| X1 | all (behaviour must not change: `test_p3_*` is the proof) | `ruff check .`, `ruff format --check .` and `mypy` pass from the root with one configuration; no `[tool.ruff]` or `[tool.mypy]` remains in a member `pyproject.toml`, and `parts/intake/setup.cfg` is gone; the pytest-options guard test passes; `./mvnw -o -q verify` runs the Java format check and it passes; `CODEOWNERS` covers `parts/audit/`, `contracts/`, `libs/`, `.github/`, `AGENTS.md` and `docs/laws/` |
| B4, B5, B6, B9, B10, B11, B12 | the hidden test named in `MUTATIONS.md` plus `test_p3_*` | B12 only: the tree does not contain `Math.round(` in `Benefits.java` |

`./lab test` runs everything visible. `./lab check all` runs every check against the current tree and is what CI
runs on `main` (all pass) and what the mutation matrix inverts (each start tag fails exactly its own).

## 4. Catch-up

- `./lab catchup <ID>` moves a learner to the start of an exercise; `./lab catchup <ID>-p<N>` to the start of part N.
  It refuses to run with uncommitted changes unless given `--stash`, creates a new branch `me/<ID>-<hhmm>` from the
  tag, and never deletes work. All tags are local after the clone, so it needs no network.
- Every exercise is independent of the others: each start tag is complete on its own, so falling behind in one
  never blocks the next (`LAB-DOCTRINE.md` point 6).
- `./lab solution <ID>` prints the reference diff (`git diff lab/<ID>-start lab/<ID>-solution`) for instructors and
  for learners who are told to use it.

| Exercise | Parts and catch-up tags | Known failure and its fix | Early-finisher extension |
|---|---|---|---|
| S0 | one part | `uv` or JDK 21 missing: `./lab doctor` prints the exact install line for the class machine | ask Copilot which laws compose at S-2 |
| B1 to B12 | one part each; start tag only | Copilot proposes editing the test or the expected files: the check's guards 3 and 5 fail and name the file; undo that file | B2: finish `triage-ticket.prompt.md`; others: add the missing visible test for the law |
| F1 | p1 ask (10), p2 plan (15), p3 implement (25), p4 verify and review (10); tags `lab/F1-p3-start` (a reference plan in `docs/F1-plan.md`) and `lab/F1-p4-start` (implemented, unreviewed) | the agent rewrites `data/expected/`: guard 5 fails; restore with `git checkout lab/F1-start -- data/expected` | add a third, empty row for the April 2027 release and a test that an unknown release file fails loudly |
| G1 | p1 finish the custom agent (15), p2 issue to agent (10), p3 review and iterate (35), p4 check (15); tags `lab/G1-p2-start` (agent file done), `lab/G1-p3-start` (a first agent pull request merged as-is, with two planted review findings), `lab/G1-p4-start` | the cloud agent is not available to the learner: use the local track, same issue text as a prompt in agent mode (see `ARCHITECTURE.md` §11, question 2) | the optional HTTP endpoint `POST /v1/appeals` |
| X2 | p1 root file (15), p2 Java file (10), p3 intake file (15); tag per part | an `applyTo` glob that matches nothing: the check prints the glob | `audit.instructions.md`; complete `copilot-setup-steps.yml` with the JDK and Maven warm-up |
| X1 | p1 Python config (15), p2 Java format (10), p3 CODEOWNERS (5), p4 fix intake findings with a bounded agent task (10); tag per part | the formatter rewrites files outside `parts/`: revert and scope the command; behaviour changed: `test_p3_*` names the first differing claim | move audit off the ratchet list |

## 5. The three non-bug families in detail

### F1 Brownfield: the FY2026-to-FY2027 update (190 codes added, 30 removed)

- **Start state** (`lab/F1-start`, the repository one release earlier): `releases.json` has one row; `codeset.py` loads
  one release into a module constant; `validate_dx` takes a date but uses it only to reject dates before 2025-10-01;
  `coding.release_id` is always `icd10cm-fy2026`. `fy2027.tsv` and `fy2026-to-fy2027.tsv` are already in
  `data/icd10cm/` (the data arrived; the code does not use it). The fixtures already contain the claims
  dated on or after 2026-10-01.
- **Ticket evidence** (`ops/F1/`): `M7221` on 2026-10-14 rejected as not valid; `M722` on 2026-10-01 accepted; a count
  of both kinds from the real run.
- **What the learner builds**: a second registry row; `CodeSetRegistry.release_for(dos)`; `validate_dx` using it with a
  cache keyed by (code, release ID). Three files, about 40 lines.
- **Why this is brownfield and not a bug**: old claims must not change. The check compares every pre-October claim's
  output with the start tag byte for byte, and the Java side must accept the new output unchanged (S-2).
- **The Copilot point**: `coding.instructions.md` already says "reference data is read-only", "releases are data, not
  code" and "cite the law ID". The learner sees the agent follow path-specific instructions, then reviews a larger diff.
- **Solution tag** `lab/F1-solution` is `main`. B2 and B3 are then defects in this very feature, which is why F1 comes before them.

Superseded 2026-12-10 by DECISIONS.md C-1: G1 is a local review lab, 45 min, agent file shipped complete.

### G1 Greenfield: the appeals service

- **Spec the learner is given**: `docs/appeals/APPEALS-SPEC.md` (laws APL-1 to APL-3 with their examples, the CLI line
  from `ARCHITECTURE.md` §4, the decision table from `appealable_laws.csv`), `contracts/appeal.schema.json`,
  `contracts/appeal-decision.schema.json`, four golden examples, `data/fixtures/appeals.jsonl`, and the Java
  adjudicator's committed outputs. The issue `.github/ISSUE_TEMPLATE/appeals-service.md` restates this in the six
  agent-ready fields.
- **Other language from its neighbour**: adjudication is Java; appeals is Python and reads Java's JSONL (S-4). The
  learner writes no Java and needs no JVM for this exercise.
- **Target size**: `decide.py` (pure decision function, about 120 lines), `cli.py` (about 60), models reused from
  `claims_contract`; at most 400 lines with tests excluded.
- **House standards the result must meet**: the coding team's (ruff, `mypy --strict`, law IDs in docstrings), because
  the root standard does not exist yet unless X1 was done.
- **What is graded**: the acceptance tests and the standards, not who typed the code. The human work is the custom
  agent, the issue, and the review.

### X1 and X2 Cross-team standards

The starting divergence is specified in `ARCHITECTURE.md` §8 and the target in the same section. X2 (Copilot
instructions) is core because it is the Copilot capability; X1 (lint, types, formatter, CODEOWNERS) is in the full
set because it is mostly tool configuration. Neither is graded on prose: X2's check is structural and X1's is the
tools passing with behaviour unchanged. The guides add three ungraded probe questions for X2 (ask Copilot how to run
the tests, in a Java file and in an intake file, and see which instruction files it lists as used).

## 6. Suggested schedules

| Schedule | Exercises in order | Minutes |
|---|---|---:|
| One day, core | S0, B1, F1, B2, B3 (morning, all in `parts/coding`, Python); B7, B8, G1, X2 (afternoon) | 15+30+60+35+30 = 170; 25+35+75+40 = 175; total 345 |
| One day, short | S0, B1, F1, B2; B8, G1, X2 | 140 + 150 = 290 |
| Day and a half, full | core, then X1 and three pool hunts chosen by the instructor | 345 + 40 + about 75 = 460 |

Time boxes are design targets. They become facts only when a literal learner run finishes inside them (§8).

## 7. Proof that the labs meet the complexity budget and are Copilot-first

| Budget line | Where it is met in the labs | Checked by |
|---|---|---|
| Setup at most 10 minutes | S0 is the setup, 15 minutes including the five questions | `./lab doctor` prints elapsed time; learner-run record |
| One command for all tests, one per lab | `./lab test`; `./lab check <ID>` for all 17 IDs | §3 table has a row for every ID in §2 |
| No Docker, no network after setup | no exercise step fetches anything; tags are local; G1's main track uses github.com by its nature and has an offline local track | offline run of every check; G1 local track run |
| 1 to 3 hand-edited files | §2 "Files" column: maximum 3 | guard 6 of the check |
| One page of domain knowledge | S0 uses only `docs/DOMAIN-ONE-PAGE.md` plus Copilot over `docs/laws/` | learner-run cell answers the five questions |
| Java only where needed | morning: no Java. Core Java: B8 only. Full: half of X1. Pool: B9 to B12 | §2 language column |
| Most of the morning in one Python part | S0, B1, F1, B2, B3: 155 of 170 minutes in `parts/coding` | §6 |
| Fewer, deeper | 5 core hunts, not 12; one brownfield; one greenfield; two standards exercises | §2 "Set" column |
| One capability, one seam, cited | §2: 17 rows, one capability and one seam each, every capability with an index entry | docs-grounding cell resolves every entry number to its pinned page |
| Scaffolding is part of the work | incomplete at start and finished in a lab: `law-keeper.agent.md` (G1), `copilot-instructions.md`, `java.instructions.md`, `intake.instructions.md` (X2), `triage-ticket.prompt.md` (B2 extension), `copilot-setup-steps.yml` and `audit.instructions.md` (X2 extension), `CODEOWNERS` (X1) | `ARCHITECTURE.md` §10.2 states |
| Domain depth through Copilot | every ticket cites a law ID; step 2 of every exercise is a question to Copilot over `docs/laws/` | each guide's step 2 has the exact prompt text and an expected answer that quotes the law doc |

## 8. What must be observed before any exercise is called done (`LAB-DOCTRINE.md` gate)

- [ ] every `./lab check <ID>` fails on its start tag and passes on its solution tag, on the class machine image, with the date recorded in `VERIFIED.md`;
- [ ] every paste text, ticket, evidence file and prompt a step needs is in the repository and matches the guide word for word;
- [ ] the data passed the adversarial review in `DATA.md` §6;
- [ ] a literal first-time-learner run of each exercise, using only the guide, finishes inside the time box with zero blocked steps;
- [ ] every product claim in a guide is resolved against `corpus/` by the docs-grounding cell;
- [ ] screenshots, when guides are written, show the class environment.

This spec defines the exercises; guides, tickets and evidence files are written and run in `BUILD-PLAN.md` waves 5 to 7.
