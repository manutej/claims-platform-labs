# Claims platform: architecture

Status: design spec dated 2026-12-09; the laws are in `ONTOLOGY.md` and the data in `DATA.md`. Owner steers applied: polyglot Java 21 and
Python 3.12; core content, no storytelling; **Copilot-first, low complexity** (`planning/next-gen-labs/DECISIONS.md`).
§9 is the binding complexity budget and §10 the Copilot-first design; both are checked by tests, not by reading.

## 1. The system in one picture

```
raw FHIR-shaped Claim JSON (data/fixtures/claims.jsonl)
   │
   ▼  Python                Python                 Java                 Java                  Python
 intake ──claim──▶ coding ──coded-claim──▶ edits ──edited-claim──▶ adjudication ──adjudicated-claim──▶ audit
   │                 │                      │                         │                              │
   └────────────── rejects.jsonl (every stage appends: claim_id, stage, law, reason) ◀──────────────┘
                                                                      │
                                                                      ▼  Python (built by learners)
                                                                   appeals ──appeal-decision──▶
```

One record per line. Each stage reads the previous stage's file, appends one section, writes the next file (CON-3).
No database, no queue, no container. A stage is a function `record -> record | reject` plus read-only tables.

## 2. Which parts are Java, which are Python, and why

| Part | Language | Why this is the realistic split | Product-code cap (lines) |
|---|---|---|---:|
| `contract-py` | Python | typed models of the shared schema for the Python parts | 150 |
| `intake` | Python | parsing and validating semi-structured input is where Python teams usually sit; quick to change when a submitter's format drifts | 450 |
| `coding` | Python | reference-data work (load a CMS file, look up, compare releases) is data-team work; **the morning's labs live here** | 650 |
| `audit` | Python | analytics over finished claims; the people who write these rules write Python | 300 |
| `appeals` | Python | new service; the brief requires "the other language from its neighbour", and its neighbour, adjudication, is Java | 400 (learner-built) |
| `contract-java` | Java | records for the same schema | 250 |
| `edits` | Java | long-lived rules engine over large tables; in-house payment cores are typically JVM | 550 |
| `adjudication` | Java | money, benefits and payment decisions: the system of record, strongest typing, most review | 750 |
| **Total** | | | **3,500** (binding ceiling 5,000) |

Java appears in a learner's day only where an exercise needs it: one bug hunt in `edits`, the Java half of the
cross-team standards exercise, and as a black box whose committed output files `appeals` reads. Nobody has to write Java to
finish the morning. Line counts exclude tests, blank lines and comments and are enforced (§9).

## 3. The shared contract

- **Where**: `contracts/*.schema.json`, JSON Schema draft 2020-12, `additionalProperties: false` everywhere.
- **Files** (8): `claim` (intake output), `coded-claim`, `edited-claim`, `adjudicated-claim`, `audited-claim` (each is
  `allOf` the previous one plus one section), `reject`, `appeal`, `appeal-decision`.
- **Input shape**: intake reads a small subset of the HL7 FHIR R4 `Claim` resource (CC0 [S50, S51]):
  `resourceType`, `id`, `created`, `contained[Patient].identifier[0].value`, `contained[Patient].birthDate`,
  `provider.identifier.value`, `careTeam[0].provider.identifier.value`, `diagnosis[].sequence`,
  `diagnosis[].diagnosisCodeableConcept.coding[0].code`, `item[].sequence`, `item[].servicedDate`,
  `item[].productOrService.coding[0].code`, `item[].modifier[].coding[0].code`, `item[].quantity.value`,
  `item[].net.value`, `item[].locationCodeableConcept.coding[0].code`. `contracts/FHIR-MAPPING.md` lists each field
  against its FHIR path. The repository says "FHIR-shaped", never "FHIR-conformant" [S52].
- **Internal record** (after intake), abridged:

```json
{"schema_version":"1.0","claim_id":"CLM-2026-000131","received_date":"2026-11-03",
 "member":{"member_id":"ZZM000000042","dob":"2007-12-20"},
 "billing_npi":"1900000010","rendering_npi":"1900000028",
 "diagnoses":[{"seq":1,"raw":"S72.001A"}],
 "lines":[{"line":1,"dos":"2026-10-14","pos":"11","procedure":"ZZ120","modifiers":["RT"],"units":1,"billed_cents":18500,"dx":[1]}],
 "coding":{"release_id":"icd10cm-fy2027","status":"accepted","diagnoses":[{"seq":1,"code":"S72001A"}]},
 "edits":{"tables_version":"plan-2026.4","lines":[{"line":1,"status":"pass"}]},
 "adjudication":{"lines":[{"line":1,"allowed_cents":18500,"paid_cents":14800,
     "adjustments":[{"group":"MEMB","reason":"MEMB-202","amount_cents":3700,"law":"ADJ-3"}]}]},
 "audit":{"findings":[]}}
```

- **Types on both sides: validated, not generated.** Python has hand-written Pydantic v2 models in
  `libs/contract-py`; Java has hand-written records with Jackson in `libs/contract-java`. Neither is generated. Both
  are held to the schema by the same golden files in `contracts/examples/` (about 16 small JSON files): each side's
  test validates every example against the schema, reads it into its types and writes it back byte-identically
  (CON-1). Reason for no code generation: a generator is a second build system, and the round-trip test catches the
  same drift with one test per language that a learner can read in a minute.
- **Cross-language proof**: the Python stages' output for the fixture batch is committed as
  `data/expected/coded.jsonl`; the Java tests read that file (S-2). Java's output is committed as
  `data/expected/adjudicated.jsonl`; the Python tests read that (S-4). So each language's tests run without the
  other toolchain installed, and a contract break still fails on both sides.

## 4. Running it offline in a class

Every part is a command-line filter over JSONL. HTTP is optional and thin.

| Part | CLI (stdin JSONL to stdout JSONL; rejects to `--rejects`; amended by `WAVE2-RULINGS.md` R-1) |
|---|---|
| intake | `uv run claims-intake --profile fictional --reference data --rejects out/rejects.jsonl < data/fixtures/claims.jsonl > out/claim.jsonl` |
| coding | `uv run claims-coding --reference data --rejects out/rejects.jsonl < out/claim.jsonl > out/coded.jsonl` |
| edits | `./lab run edits --plan data/plan` (the lab script runs `java -cp` over the built classes; no fat jar) < out/coded.jsonl > out/edited.jsonl` |
| adjudication | `./lab run adjudication --plan data/plan` (as edits) < out/edited.jsonl > out/adjudicated.jsonl` |
| audit | `uv run claims-audit --plan data/plan < out/adjudicated.jsonl > out/audited.jsonl` |
| appeals | `uv run claims-appeals --adjudicated out/adjudicated.jsonl --readjudicated data/expected/readjudicated.jsonl < data/fixtures/appeals.jsonl > out/appeal-decisions.jsonl` (the second file is the Java adjudicator's committed output for the corrected claims, so appeals needs no JVM) |

The `lab` script wraps them: `./lab run pipeline` runs all five in order into `out/`; `./lab run coding` runs one.

One convention for the five stage filters (`WAVE2-RULINGS.md` R-1):

- Records come in on stdin and go out on stdout, one JSON record per line; logs go to stderr (G-4). No positional arguments.
- `--reference DIR` (intake, coding; default `data`) is the root of the reference tree. `--plan DIR` (edits, adjudication,
  audit; default `data/plan`) is the plan-table directory. Defaults are relative to the working directory.
- `--rejects FILE` (intake and coding, the two stages that refuse whole claims; required) is opened for append and created
  if missing. Edits and adjudication deny lines and audit adds findings, so they write no reject and take no such flag.
- Exit codes: 0 when the run finished, however many claims were refused or lines denied; 2 for a usage error (unknown
  flag, missing value); 1 for anything else (a table that cannot be read, an input line that is not a record of the
  stage's input shape). On 1 or 2 the message on stderr names the line number or the flag and carries no claim content.
- Python: console script `claims-<part>` = `claims_<part>.cli:main`, with `main(argv: list[str] | None = None) -> int`.
  Java: `<Part>Cli.main(String[] args)`, which does the same and ends with `System.exit(code)` only when the code is not 0.

**HTTP layer (optional, two parts only).** `adjudication` ships `HttpMain` on the JDK's built-in
`com.sun.net.httpserver` (no framework, at most 60 lines): `POST /v1/adjudicate` takes one edited-claim record and
returns one adjudicated record. It binds only to the loopback address, never a wildcard. It calls the function the CLI calls. The `appeals` spec has one endpoint of
the same kind (`POST /v1/appeals`, Python standard library `http.server`); it is an early-finisher extension and
the done-check ignores it. No lab step requires a running server. A realistic framework (Spring Boot, FastAPI) is rejected on the
budget: each adds a dependency tree, a start-up time and a class of failure that teaches nothing about Copilot.

**Offline rule.** `./lab setup` is the only step that uses the network. After it, `./lab` exports `UV_OFFLINE=1` and
passes `-o` to Maven. Reference data is vendored (`DATA.md` §2), so no lab downloads anything.

## 5. Build tools

| Side | Choice | Why | Rejected |
|---|---|---|---|
| Java | **Maven** through the committed wrapper `./mvnw`, one multi-module `pom.xml` (`libs/contract-java`, `parts/edits`, `parts/adjudication`), Java 21 `release`, JUnit 5, Jackson, a JSON Schema validator in test scope | the most common in-house build; declarative, so a learner and Copilot can both read it; `dependency:go-offline` gives a clean offline story | Gradle: installed here and fine, but a second DSL adds load with no lab pay-off. The wrapper for it is not shipped |
| Python | **uv** workspace with a committed `uv.lock`; members `libs/contract-py`, `parts/intake`, `parts/coding`, `parts/audit` (later `parts/appeals`); one `.venv` at the root; pytest, ruff, mypy, Pydantic v2, `jsonschema` as dev dependencies | one command installs an exact, locked environment in seconds; per-member `pyproject.toml` files are where the teams' divergent standards live (§8) | pip plus `requirements.txt`: no lock, slower, and the seed audit shows how two dependency lists drift apart |
| Both | the `lab` script (POSIX shell, about 120 lines, not product code) | one entry point for learners and for the done-checks | Make (absent on stock Windows), a Python task runner (hides the real commands), Docker (banned by the budget) |

Exact library versions are pinned in wave 0 of `BUILD-PLAN.md` from the registries on the day, not in this spec.

## 6. Repository layout (what a learner clones)

```
claims-platform/
  README.md                      10-minute setup, the one-command table, the lab index
  lab  lab.cmd                   the runner: setup | doctor | test | run | check <ID> | catchup <ID> | budget
  AGENTS.md                      agent instructions: commands, layout, law-ID convention            (complete at start)
  CODEOWNERS                     (incomplete at start: see §7)
  pom.xml  mvnw  .mvn/           Java build
  pyproject.toml  uv.lock        Python workspace root
  contracts/                     8 schemas, examples/, FHIR-MAPPING.md
  docs/
    DOMAIN-ONE-PAGE.md           everything a learner must know before starting (one page)
    laws/                        global.md contract.md intake.md coding.md edits.md adjudication.md audit.md seams.md
    appeals/APPEALS-SPEC.md      the greenfield spec (APL laws, CLI, examples)
  libs/contract-py/src/claims_contract/      models.py  canonical.py
  libs/contract-java/src/main/java/lab/claims/contract/   ClaimRecord.java ...  CanonicalJson.java  Money.java
  parts/
    intake/        pyproject.toml  src/claims_intake/{cli,parse,npi,dedupe,procedure,log}.py   tests/
    coding/        pyproject.toml  src/claims_coding/{cli,normalize,codeset,validate,sequencing,age}.py   tests/
    audit/         pyproject.toml  src/claims_audit/{cli,rules}.py   tests/
    edits/         pom.xml  src/main/java/lab/claims/edits/{EditsCli,PtpTable,PtpEdit,MueTable,MueEdit}.java   src/test/java/...
    adjudication/  pom.xml  src/main/java/lab/claims/adjudication/{AdjudicationCli,HttpMain,TimelyFiling,Pricing,Benefits,Eligibility}.java   src/test/java/...
  data/
    icd10cm/ hcpcs/ mce/ pos/   vendored CMS-derived tables, plain TSV; SOURCES.json LICENSES.md VERIFIED.md   (DATA.md §2; built)
    fetch/fetch_cms.py          maintainer-only typed fetcher; learners never run it
    plan/          fictional tables: pairs, limits, fees, benefits, reason codes, members, providers
    fixtures/      claims.jsonl  appeals.jsonl  labels.jsonl
    expected/      pipeline.jsonl coded.jsonl adjudicated.jsonl readjudicated.jsonl counts.json control-totals.json
  tests/data/      the data layer's own tests (21, built)
  tickets/         one markdown ticket per exercise (the fixture text a learner starts from)
  ops/             the evidence each ticket points at: log excerpts and reports produced by a real run
  .labcheck/       acceptance.tar (the acceptance tests) and baseline.json; hidden from search by .vscode/settings.json
  .github/
    copilot-instructions.md            (stub at start)
    instructions/                      coding.instructions.md contracts.instructions.md java.instructions.md (stale)
    prompts/                           explain-law.prompt.md add-law-test.prompt.md triage-ticket.prompt.md (incomplete)
    agents/law-keeper.agent.md         (skeleton at start)
    ISSUE_TEMPLATE/                    bug-law.yml feature-law.yml appeals-service.md
    workflows/                         ci.yml copilot-setup-steps.yml (Python only at start)
  .vscode/settings.json  extensions.json
```

Not in the learner repository: this `spec/` directory's `MUTATIONS.md` and `BUILD-PLAN.md`, the build team's
TypeScript tools (`tools/*.ts`, run with bun), and the raw CMS downloads (`data/fetch/.cache/`, git-ignored).

`.labcheck/` is out of sight, not secret. A learner or an agent who opens it sees the acceptance tests. That is
acceptable: the same behaviour is stated in `docs/laws/`, and the check also verifies that the acceptance archive
and the visible tests were not weakened (`LABS.md` §3).

## 7. CODEOWNERS teams

Team handles are placeholders to be replaced when a real GitHub organisation is created for a class.

| Path | Owner team | At the start tag |
|---|---|---|
| `parts/intake/` | `@claims-lab-org/team-intake` | present |
| `parts/coding/`, `data/icd10cm/`, `data/hcpcs/`, `data/mce/`, `data/pos/` | `@claims-lab-org/team-coding` | present |
| `parts/edits/` | `@claims-lab-org/team-edits` | present |
| `parts/adjudication/`, `data/plan/` | `@claims-lab-org/team-adjudication` | present |
| `parts/audit/` | `@claims-lab-org/team-audit` | **missing** |
| `contracts/`, `libs/` | `@claims-lab-org/team-platform` plus both neighbours of the changed schema | **missing** |
| `.github/`, `AGENTS.md`, `CODEOWNERS`, `docs/laws/` | `@claims-lab-org/team-platform` | **missing** |

The three missing rows are the CODEOWNERS half of exercise X1. Why they matter: instruction files guide a model and
"aren't an enforcement boundary" (`corpus/vscode-docs/docs/agents/run/security.md:55`, via
`research/production-practices-2026-12/official.md` P8), so the files that steer agents need an owner and a review rule.

## 8. Deliberately divergent starting standards

Realistic and inconsistent on purpose. Each row is true at every start tag except X1's solution.

| Team | Lint and format | Types | Test config | Pre-commit | Copilot instructions |
|---|---|---|---|---|---|
| coding (Python) | `ruff` with a strict rule set and `ruff format`, line length 100, in `parts/coding/pyproject.toml` | `mypy --strict`, clean | `[tool.pytest.ini_options]`, warnings as errors | yes, team-local `.pre-commit-config.yaml` | `coding.instructions.md`, complete |
| intake (Python) | `flake8` settings in `parts/intake/setup.cfg`, line length 120, no formatter; 30 to 40 ruff findings if ruff is run | none; public functions have partial hints; about 25 `mypy --strict` errors | pytest options under a `[tool:pytest]` header in `pytest.ini`, where pytest ignores them, so the team's coverage gate has never run (idea from the seed audit §1; no file copied) | none | none |
| audit (Python) | nothing | nothing; untyped `dict` records instead of the contract models in two functions | bare `pytest` | none | none |
| edits (Java) | **no formatter**; mixed tabs and spaces, wildcard imports | javac defaults, no `-Xlint` | JUnit 5 | none | shares `java.instructions.md`, which is stale: it says "build with Gradle" and names a package that does not exist |
| adjudication (Java) | a `checkstyle.xml` is committed but bound to no Maven phase, so it never runs | `-Xlint:all` set, 6 warnings | JUnit 5 | none | same stale file |
| platform (`contracts/`, `libs/`) | follows coding's rules | `mypy --strict` | as coding | none | `contracts.instructions.md`, complete |
| repo-wide | no root config | | `ci.yml` runs `./lab test` only | | `.github/copilot-instructions.md` is an 8-line stub with one stale command (`pytest src/`) |

Target after the cross-team exercises (the X1 and X2 solutions):

- one root `[tool.ruff]` and `[tool.mypy] strict = true` in the root `pyproject.toml`; member overrides deleted; intake
  passes both; audit passes both or sits on a short, named ratchet list (`# X1-debt`) with a ticket; the `pytest.ini` header bug fixed and a guard test proves the options are read;
- Java formatted by one formatter plugin bound to `verify` in the root `pom.xml`, with `-Xlint:all -Werror`;
- one root `.pre-commit-config.yaml` (ruff, ruff format, mypy, the Java format check);
- `CODEOWNERS` complete;
- `.github/copilot-instructions.md` complete and short; one `*.instructions.md` per team with an `applyTo` glob that
  matches real files; the stale Java file corrected; no instruction repeated in two files.

The exercise is graded on the tools passing and the instruction files' structure (`LABS.md` X1, X2), never on prose.

## 9. Complexity budget (binding) and proof that this design meets it

`./lab budget` (the build team's `tools/budget.ts` in CI; a shell subset for learners) fails the build when a
numeric line is exceeded. "How proved" says what the verifier cell must observe.

| Budget line (owner steer) | Design value | How proved |
|---|---|---|
| Product code at most about 5,000 lines | cap 5,000; design sum 3,500 including the learner-built appeals | line count of `libs/*/src` and `parts/*/src` excluding tests, blanks, comments |
| No part over about 800 lines | largest is adjudication at 750 | same count per part; caps in `budget.json` |
| Setup at most 10 minutes | `./lab setup` = `uv sync --frozen`, `./mvnw -q -B -DskipTests package dependency:go-offline`, `./lab doctor` | timed from a fresh clone on the class machine image with an empty cache; recorded in `VERIFIED.md`; target under 6 minutes on a 50 Mbit link |
| One command runs all tests | `./lab test` (pytest for every Python member, then `./mvnw -o -q verify`); target under 90 seconds | timed in CI |
| One command checks each lab | `./lab check <ID>` for every ID in `LABS.md` | the learner-run cell executes each one on the start tag (must fail) and the solution tag (must pass) |
| No Docker, no network after setup | no Dockerfile, compose file or devcontainer in the repository; `lab` forces offline flags | `tools/offline.ts` runs `./lab test` and every `./lab check` with networking disabled |
| A learner touches 1 to 3 files per exercise | per-exercise list of hand-edited files in `LABS.md` §2; the largest is 3. Two exercises also produce tool- or agent-written files that the learner reviews but does not write: X1 (formatter and lint fixes) and G1 (the agent's pull request). That reading of "touches" is stated here so the owner can overrule it | `./lab check` reports the files changed since the start tag, split into hand-edit paths and generated paths, and warns above the listed number |
| Domain knowledge to start is one page | `docs/DOMAIN-ONE-PAGE.md`, at most 60 lines | line count; the learner-run cell answers its five self-check questions using only that page and Copilot |
| Fewer, deeper laws (steer e) | 29 laws, cap 30, plus 7 compositions; 12 mutations, cap 12, of which 5 are core | count of law headings; count of mutation tags |
| Java only where an exercise needs it | 1 of 5 core bug hunts (B8), half of X1, 4 pool hunts; 0 Java files written in the greenfield; none in the morning | `LABS.md` §2 language column |
| Dependencies stay small | Python runtime: Pydantic only. Java runtime: Jackson only. Everything else is test or tooling scope | `uv tree` and `mvn dependency:tree` snapshot compared in CI |

What was cut to stay inside the budget: a database, a message bus, service frameworks, code generation, a web UI,
ICD-10-PCS, the tabular XML (Excludes notes), free-text coding search, the seed's machine-learning and retrieval code.

## 10. Copilot-first design

The repository is built so that the fastest way to do each job is to use Copilot well, and so that Copilot has
what it needs in the repository: stated commands, stated laws, small files, fast tests.

### 10.1 Design rules that follow from it

1. **Laws are in-repository documents with stable IDs.** `docs/laws/*.md` uses the headings `### COD-3 ...` and the
   fixed fields Law, Why, Yes, No, Test. Code, tests, rejects, logs and tickets all cite the same IDs, so "explain
   COD-3 and show where it is enforced" is answerable from the workspace alone.
2. **The domain is asked for, not studied.** A learner reads one page, then asks Copilot about the law docs. The
   ICD-10-CM depth (98,000 rows a release, real headers, real 7th characters, a real 190 and 30 difference) is there
   so the answers are true and the bugs are real, not so anyone memorises it.
3. **Every function a lab touches is under 40 lines in a file under 150**, with the law ID in its docstring, so a
   diff is reviewable and an agent's change is bounded.
4. **One feedback command.** `./lab test` is in `AGENTS.md`, the instructions file and the setup-steps workflow, so
   a local agent, the cloud agent and a person all verify the same way.
5. **Tickets are written as agent-ready issues**: observed behaviour, expected behaviour with a law ID, evidence file,
   acceptance command, files in scope, files out of scope.
6. **Scaffolding is part of the product and is itself under CODEOWNERS** (§7).

### 10.2 Scaffolding shipped, and what starts incomplete

"Incomplete" items are exercises: finishing them is the work. Docs entries are `corpus/INDEX.md` numbers.

| File | Purpose | State at start tags | Finished in | Docs |
|---|---|---|---|---|
| `AGENTS.md` | setup, test and check commands; layout; "cite a law ID in every change"; files agents must not edit (`contracts/`, `.labcheck/`, `data/expected/`) without being asked; "search the 6 MB code tables with grep, do not open them whole" | **complete** (25 lines) | | 1.2.3.3, 1.4.10 |
| `.github/copilot-instructions.md` | repository-wide instructions | **incomplete**: 8-line stub with a stale test command | X2 | 1.3.1.3.2.2, 2.48 |
| `.github/instructions/coding.instructions.md` | `applyTo: "parts/coding/**"`; typing, law citations, reference data is read-only | **complete** | | 2.48, 1.4.10 |
| `.github/instructions/contracts.instructions.md` | `applyTo: "contracts/**,libs/**"`; schema changes need examples and both languages | **complete** | | 2.48 |
| `.github/instructions/java.instructions.md` | Java rules for `edits` and `adjudication` | **incomplete**: stale (Gradle, wrong package), no `applyTo` | X2 | 2.48 |
| `.github/instructions/intake.instructions.md` | intake team rules | **missing** | X2 | 2.48 |
| `.github/instructions/audit.instructions.md` | audit team rules | **missing** | X2 extension | 2.48 |
| `.github/prompts/explain-law.prompt.md` | "explain law ${input:lawId}: quote the law doc, list the functions and tests that cite it" | **complete** | used from B1 on | 1.2.3.6 |
| `.github/prompts/add-law-test.prompt.md` | "write one failing test for ${input:lawId} from its Yes and No examples; do not change product code" | **complete** | used in B3 | 1.2.3.6, 2.38 |
| `.github/prompts/triage-ticket.prompt.md` | turn a ticket and its evidence file into a suspected law and a reproduction command | **incomplete**: front matter only | B2 extension | 1.2.3.6 |
| `.github/agents/law-keeper.agent.md` | the one custom agent: a read-only reviewer that maps a diff to law IDs, names the tests that prove each, and refuses to edit | **incomplete**: skeleton (name, description, empty tool list and body) | G1 part 1 | 1.2.4.4, 1.4.9, 2.47 |
| `.github/workflows/copilot-setup-steps.yml` | environment for the Copilot cloud agent (the coding agent): one `copilot-setup-steps` job | **incomplete**: installs uv and runs `uv sync --frozen`; no JDK or Maven warm-up, so the agent cannot run the Java tests | X2 extension (Python-only is enough for G1) | 1.3.1.3.3.5 |
| `.github/ISSUE_TEMPLATE/bug-law.yml`, `feature-law.yml` | issue forms with the six fields of rule 5 | **complete** | | 1.3.1.5.2 |
| `.github/ISSUE_TEMPLATE/appeals-service.md` | the pre-written greenfield issue | **complete** | assigned in G1 | 1.3.1.5.2 |
| `docs/laws/`, `docs/DOMAIN-ONE-PAGE.md`, `docs/appeals/APPEALS-SPEC.md` | grounding documents | **complete** | | 2.83, 2.27 |
| `.github/workflows/ci.yml` | runs `./lab test` | **complete**; lint and type jobs are added in X1 | X1 | |
| `CODEOWNERS` | review ownership | **incomplete** (§7) | X1 | |

Product claims in this table (file locations, the single-job rule for the setup-steps workflow, `applyTo`, which
surfaces read `AGENTS.md`) were read from the pinned corpus on 2026-12-09:
`github-docs/.../customize-the-agent-environment.md:47-51`, `vscode-docs/docs/agents/reference/custom-instructions-reference.md:81`,
`vscode-docs/docs/agents/reference/custom-agent-file-reference.md:41`, `github-docs/.../custom-instructions.md:55,86-88`.
The docs-grounding cell in `BUILD-PLAN.md` re-checks every one before a guide is written.

### 10.3 Proof that the design is Copilot-first

| Claim | Evidence the verifier checks |
|---|---|
| Copilot can answer domain questions from the repository | for each of the 29 laws, `grep -rn "<ID>" docs/laws parts libs` finds the law doc, at least one product function and at least one test |
| An agent can verify its own work | `AGENTS.md` and `copilot-setup-steps.yml` both contain `./lab test`; the command exits non-zero on any failure |
| Each exercise needs one capability at one seam | the pairing table in `LABS.md` §2 has exactly one capability and one seam per row, each with a corpus entry |
| Scaffolding is designed, not bolted on | every file in §10.2 exists at the first start tag in its stated state; `tools/scaffold.ts` asserts the states |
| Incomplete items are finishable in the time box | the learner-run cell completes X2 and G1 part 1 inside their boxes |

## 11. Open questions (ASK)

1. **Class machine**: the `lab` script assumes a POSIX shell (Codespaces, macOS, Linux, or Git Bash on Windows).
   `lab.cmd` forwards to Git Bash. If the class uses stock Windows PowerShell with no Git Bash, the runner needs a
   PowerShell twin; nothing else changes.
2. **Cloud agent entitlement**: G1's main track assigns an issue to the Copilot cloud agent. If learners' plans or the
   class organisation's policy do not allow it, the catch-up track (local agent with the same issue text) becomes the
   main track. Decide before the guide is written.
3. **Repository home**: the lab repository is designed to live as its own GitHub repository so tags, issues and the
   cloud agent work. Per `DECISIONS.md` it is created only when the owner asks; until then it is built under `lab-repos/claims-platform/`.
