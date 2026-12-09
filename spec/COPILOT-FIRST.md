# Claims platform: Copilot-first lab design

Status: design proposal, 2026-12-09. Nothing here has been run, so every time and every "Copilot will" is a design
target until a literal learner run proves it (`LAB-DOCTRINE.md` points 2 and 5). Owner steer: "not make the labs
exceedingly complex but design it to leverage Copilot from the ground up." Inputs: `LABS.md`, `ARCHITECTURE.md`,
`SIMPLICITY-REVIEW.md`, `BUILD-PLAN.md`, the acceptance tests' entry-point headers. `MUTATIONS.md` was not read: traps
in §3 are described from `LABS.md` only. This file changes no code, test, tag or other spec; §4.3 and §5 list what
the orchestrator and the owner must schedule or decide.

Citations: `GH/` = `corpus/github-docs/content/copilot/`, `RE/` = `corpus/github-docs/data/reusables/copilot/`,
`VS/` = `corpus/vscode-docs/docs/agents/`. Every product claim below was looked up with `bun corpus/tools/find.ts`
on the pinned corpus. Claims with no match are listed in §2.4 and nothing relies on them.

## 0. Three findings that shape the design

1. **Prompt files do not run in the harness the docs tell us to use.** The pinned VS Code docs say to "Start with
   the Copilot harness" (`VS/run/agent-harnesses.md:32`), that the Local harness "is deprecated and will be removed
   by **February 2027**" (`VS/run/agent-harnesses.md:26`), and that prompt files "are available in Local harness
   sessions ... only" (`VS/concepts/customization.md:49`; also `VS/agent-troubleshooting/troubleshooting.md:59`,
   `VS/reference/custom-agent-file-reference.md:275`: "Other harnesses don't load prompt files"). The docs name the
   replacement: "For a workflow that you want to reuse with a skills-compatible agent, create an agent skill"
   (`VS/agent-troubleshooting/chat-debug-view.md:77`). So the recurring lab moves ship as **agent skills**; prompt
   files become one optional legacy twin (§2.2, decision D1). `LABS.md` B1 and B3 name prompt files as the capability
   and must change with that decision.
2. **Three labs carry more than one language or more than one capability.** F1's check runs a Java test; X1 is
   Python and Java plus four tools; G1 is a custom agent, a cloud agent and a pull-request review in one row.
3. **The done-check is harder to read than the labs.** Seven guards, a hashed archive, and up to eight clauses for
   one exercise (`LABS.md` §3). A learner cannot read that in a minute, and a false FAIL blocks a step.

## 1. Complexity audit

Target per lab: one language, at most 3 hand-edited files, one command, a done-check read in under a minute.
"In head now" is what `LABS.md` §2 and §3 make a first-time learner hold.

| ID | In head now (files; laws in the check; languages; commands) | Not what the lab teaches | Proposed |
|---|---|---|---|
| S0 | 0 files; no law; both toolchains through `./lab doctor`; `setup`, `doctor`, `test`; five questions | JDK install for a morning with no Java; five questions | **Keep.** Three questions. Doctor checks Python only by default (§4.1). Add one step: confirm the session target is Copilot and the customization files are listed (§2.3) |
| B1 | 1 file; COD-1 plus S-1, P-1, P-3 test groups; Python; `check` | three extra law families in the output | **Keep** as on-ramp. Capability becomes "a skill grounds the fix in a law" (finding 1). Check prints COD-1 only |
| F1 | 3 files; COD-3, G-1, S-2, P-3; **Python and Java** (`S2CodingToEditsTest`); `check`, `run delta`; 4 parts, 3 extra assertions | the JVM; the delta counts; two of three assertions | **Simplify.** Python only: replace the Java test with a byte comparison of `coded.jsonl` against the committed expected file. One assertion: claims dated before 2026-10-01 unchanged. `./lab run delta` moves to the early-finisher slot. Parts: plan, implement, review (3) |
| B2 | 1 file; COD-3; Python; plan mode | same file and law as B3; plan mode is slower than ask-then-edit for a one-file fix (`SIMPLICITY-REVIEW.md` §1) | **Move to pool** as a second repetition of the B3 loop. No change to its tag or check |
| B3 | 2 files; COD-3; Python; a check that runs the learner's test against two trees | nothing; this is the best Copilot lab | **Keep, core.** Loop becomes plan, red test, fix (§3). B4's "strengthen a weak test" becomes its early-finisher extension |
| B7 | 2 files; G-4 in two languages (`G4LogCanaryTest`); intake's house style and its 30 to 40 lint findings; code review of an unpredictable own diff | Java test; lint noise; a review with nothing guaranteed to find | **Move to pool**, Python test only. Code review is taught on a known diff in F1 part 3 and G1 part 3 |
| B8 | 1 file; EDT-2, S-3, P-2; Java and Maven; stale `java.instructions.md` | the stale instruction file (it is X2's subject, not B8's) | **Keep**, the one core Java lab. Ship correct instruction files on every tag except `lab/X2-start` |
| G1 | 2 hand files plus an agent-written part; APL-1 to 3, S-4, CON-1; Python; github.com; three capabilities; 400-line cap, `mypy --strict`, tool-list inspection | building the custom agent; grading agent output on size and strict types | **Simplify.** One capability: delegate from an issue, then review the pull request. `law-keeper` ships complete and is used, not built. Check: acceptance tests plus `ruff check`; the line cap is a printed warning. Part 3 always starts from the committed tag, so a slow or unavailable agent blocks nobody |
| X2 | 3 files; no law; 8 structural clauses including "no sentence appears in two files" | prose-like grading; typing the files by hand is faster than using Copilot | **Simplify.** Copilot drafts each file from `AGENTS.md`; the learner proves the effect with three probe questions. Four clauses (§4.1). Files by language, not by team (§2.1, D5). B6 becomes the "before" probe |
| X1 | 3 files plus tool-written changes; **Python and Java**; ruff, mypy, a Maven formatter, CODEOWNERS | two languages; the Maven offline-plugin risk (`BUILD-PLAN.md` risk 3); only part 4 uses an agent | **Split.** X1 becomes Python only: one root lint and type config, then a bounded agent task to clear intake's findings with behaviour unchanged. Java formatter half dropped. Instructor extra, not core. CODEOWNERS (three rows) is X2's early-finisher item |
| B4 | 2 files; COD-2; Python | duplicate of B3's test work | **Fold into B3** (extension) |
| B5 | 1 file; COD-5; Python | nothing | **Keep in pool** (debug and fix) |
| B6 | 1 file; intake; nothing graded on the capability | a demonstration, not an exercise | **Fold into X2** |
| B9 | 1 file; EDT-3; Java | nothing; 15 minutes | **Keep in pool** (inline chat) |
| B10 | 1 file; EDT-3, S-3; Java; custom agent | same agent and move as G1 part 3 | **Fold into G1 part 3** |
| B11 | 1 file; ADJ-1; Java | same capability as B5, with Java cost | **Park** |
| B12 | 1 file; ADJ-3, G-2; Java | nothing; best lesson on a green but wrong change | **Keep in pool** |

Result: **7 core** (S0, B1, F1, B3, B8, G1, X2), **5 pool** (B2, B5, B7, B9, B12), **1 extra** (X1, Python only),
**4 folded or parked** (B4, B6, B10, B11). All four families stay: greenfield G1; brownfield F1; cross-team standards
X2 (and X1); day-to-day B1, B3, B8 and the pool. Java in a core day: B8 only. Every core lab is one language and at
most 3 hand-edited files. The method shrinks from five steps to three, **Ask, Change, Check**, with Plan added only
in F1 and B3 where the change spans more than one function.

## 2. The Copilot surface the repository ships

### 2.1 File list

| # | File | Read by (pinned docs) | State |
|---|---|---|---|
| 1 | `AGENTS.md` | VS Code Copilot harness as project instructions (`VS/reference/custom-instructions-reference.md:25`, `:124`); cloud agent and code review (`GH/reference/custom-instructions-support.md:39-57` with `RE/ci-support-agents-all.md:1`, `RE/ci-support-ccr-only.md:1`). Local harness reads it only while `chat.useAgentsMdFile` is on (`VS/reference/ai-settings.md:374`) | complete on every tag |
| 2 | `.github/copilot-instructions.md` | repository-wide instructions (`GH/concepts/prompting-and-context/custom-instructions.md:87`, `RE/custom-instructions-about.md:1-3`); needs no front matter (`VS/reference/custom-instructions-reference.md:59`) | complete; stale stub only on `lab/X2-start` |
| 3 | `.github/instructions/python.instructions.md` | path-specific, activated by `applyTo` (`RE/custom-instructions-path.md:4`, `VS/reference/custom-instructions-reference.md:81`, `:118`); also cloud agent and code review unless `excludeAgent` is set (`RE/custom-instructions-path.md:32-43`) | complete |
| 4 | `.github/instructions/java.instructions.md` | same | complete; stale and without `applyTo` only on `lab/X2-start` |
| 5 | `.github/instructions/data.instructions.md` | same | complete; missing only on `lab/X2-start` |
| 6 | `.github/skills/explain-law/SKILL.md` | project skills live in `.github/skills/` (`VS/reference/agent-skills-reference.md:28`, `GH/reference/customization-cheat-sheet.md:24`); invoked as a slash command (`VS/reference/agent-skills-reference.md:66`, `corpus/vscode-docs/docs/chat/chat-overview.md:37`); work with cloud agent, code review, CLI and VS Code agent mode (`GH/how-tos/copilot-on-github/customize-copilot/customize-cloud-agent/add-skills.md:19`) | complete |
| 7 | `.github/skills/law-test/SKILL.md` | same | complete |
| 8 | `.github/skills/triage-ticket/SKILL.md` | same | incomplete (front matter only); B2 extension, as today |
| 9 | `.github/agents/law-keeper.agent.md` | workspace custom agents live in `.github/agents` as `.agent.md` (`VS/reference/custom-agent-file-reference.md:41`); tool limits are applied by the harness (`VS/concepts/customization.md:74`) | complete (D8) |
| 10 | `.github/workflows/copilot-setup-steps.yml` | cloud agent, Actions-run sessions only (`RE/cloud-agent/applies-only-on-actions.md:1`) | complete, Python and JDK |
| 11 | `.github/ISSUE_TEMPLATE/appeals-service.md` | the G1 issue; an ideal issue has a problem description, acceptance criteria and file hints (`GH/responsible-use/agents.md:281`) | complete |
| 12 | `.vscode/settings.json` | `search.exclude` keeps files out of agent text search and grep (`VS/reference/workspace-context.md:87`) | complete |
| 13 | `.github/prompts/explain-law.prompt.md` | Local harness only (finding 1) | optional, D1 |

Cut from `ARCHITECTURE.md` §10.2: `coding`, `contracts`, `intake` and `audit` instruction files (replaced by 3 to 5),
`add-law-test` and `triage-ticket` prompt files (replaced by 7 and 8), `bug-law.yml` and `feature-law.yml` issue
forms (no lab uses them; tickets are files in `tickets/`). Net: 13 files instead of 16, and one mechanism per job.

Not shipped, and why: **chat modes** are the old name for custom agents ("rename them to `.agent.md`",
`VS/reference/custom-agent-file-reference.md:60`), so there is nothing separate to ship. **Hooks** would enforce the
protected paths without relying on the model, but repository hooks in `.github/hooks/*.json` are documented for the
CLI and the cloud agent (`GH/concepts/customizations/hooks.md:40`), not for the class's editor sessions, and they add
a mechanism no lab teaches; `./lab check` does that job.

Why both 1 and 2: the docs warn against repeating rules across customizations (`VS/concepts/customization.md:63`),
and no surface defines a general order between instruction files (`VS/reference/custom-instructions-reference.md:150`).
So `AGENTS.md` holds the rules, and file 2 holds only how to answer plus the one check command. That one line is
repeated on purpose, because a link to another file is "not a guarantee that its contents are included"
(`VS/reference/custom-instructions-reference.md:136`).

### 2.2 Draft contents

**1. `AGENTS.md`**

```markdown
# Claims platform: instructions for agents
A small claims pipeline. Python 3.12 with uv: parts/intake, parts/coding, parts/audit, parts/appeals.
Java 21 with Maven: parts/edits, parts/adjudication. Stages read and write JSON lines; schemas are in contracts/.

## Commands (offline; do not call pytest, uv or mvn yourself)
- `./lab test <LAW-ID>`        the tests for one law, for example `./lab test COD-3`
- `./lab test`                 all Python tests; add `--java` after changing Java
- `./lab check <LAB-ID>`       the done-check for an exercise, for example `./lab check B3`
- `./lab lookup <code> <date>` one row of the code table in force on that date of service

## Rules
1. Every behaviour is a law with an ID (COD-3, EDT-2). Laws are in docs/laws/. docs/laws/INDEX.md maps each law to
   its function and its test. Read the law before changing code. Cite its ID in the docstring and in your summary.
2. Fix the function that implements the law. Never special-case a claim ID, a code or a date taken from a ticket.
3. Do not edit contracts/, data/, .labcheck/ or an existing test unless the ticket lists that file.
   Add tests; never weaken, skip or delete one.
4. Do not open data/icd10cm/*.tsv or data/hcpcs/*.tsv whole (6 MB each). Use `./lab lookup`.
5. Change only the files the ticket lists as in scope. If you need another file, stop and say why.
6. Money is integer cents (G-2). The date of service decides every table lookup (G-1).
```

**2. `.github/copilot-instructions.md`**

```markdown
# Claims platform
The rules and commands are in `AGENTS.md` at the repository root.
- Check every change with `./lab test <LAW-ID>`, then `./lab check <LAB-ID>`.
- In any answer about behaviour, name the law ID and quote the law from `docs/laws/`, with the file path.
- Answer from files in this repository. If the answer is not in the repository, say so.
- Propose the smallest change: one function and one test.
```

**3. `.github/instructions/python.instructions.md`**

```markdown
---
applyTo: "parts/intake/**/*.py,parts/coding/**/*.py,parts/audit/**/*.py,parts/appeals/**/*.py,libs/contract-py/**/*.py"
---
- Python 3.12. New or changed functions have full type hints.
- One small pure function per law. Its docstring starts `<LAW-ID>: <the law in one sentence>`.
- Records are the Pydantic models in `claims_contract`. Do not pass raw dicts between functions.
- Tests are pytest, in `parts/<part>/tests/test_<law id>.py`, named `test_<law id>_<what>`.
  Expected values come from the law's Yes and No examples, never from running the code.
- Do not fix lint or type findings outside the function you are changing.
```

**4. `.github/instructions/java.instructions.md`**

```markdown
---
applyTo: "parts/edits/**/*.java,parts/adjudication/**/*.java,libs/contract-java/**/*.java"
---
- Java 21, built with Maven through `./mvnw`. There is no Gradle build. Run tests with `./lab test <LAW-ID>`.
- One static method per law. Its Javadoc starts `<LAW-ID>: <the law in one sentence>`.
- Records come from `lab.claims.contract`. Money is `long` cents through `Money` (G-2); no floating point.
- Tests are JUnit 5, named `<LawId><What>Test`, for example `Edt2ModifierTest`.
```

**5. `.github/instructions/data.instructions.md`**

```markdown
---
applyTo: "data/**,contracts/**"
---
- Reference data and schemas are read-only unless the ticket lists the file.
- `data/expected/**` is generated output. Never edit it and never regenerate it to make a test pass.
- A code-set release is a row in `data/icd10cm/releases.json`, not a branch in code.
- Tables are large TSV files. Get one row with `./lab lookup <code> <date>`.
- A schema change needs an example in `contracts/examples/` and the round-trip test in both languages.
```

Multiple patterns are comma-separated (`RE/custom-instructions-path.md:14`) and relative to the repository root
(`VS/reference/custom-instructions-reference.md:107`).

**6. `.github/skills/explain-law/SKILL.md`** (`name` must match the directory, `VS/reference/agent-skills-reference.md:63`)

```markdown
---
name: explain-law
description: Explain one claims-platform law by its ID (for example COD-3) from docs/laws, and show the function and tests that implement it. Use when a ticket, a test failure or a question names a law ID.
argument-hint: "[LAW-ID]"
---
1. Find the heading `### <LAW-ID>` in `docs/laws/`. Quote its Law, Yes and No fields exactly.
   If there is no such heading, say so and stop.
2. Find the ID in `docs/laws/INDEX.md`. Open the function and the test it lists.
3. Answer in this shape and nothing else:
   - Law: the quote, with its file path
   - Enforced in: `path::function`
   - Proved by: test path and name; list any Yes or No example that has no test
   - Check: `./lab test <LAW-ID>`
Do not edit files.
```

**7. `.github/skills/law-test/SKILL.md`**

```markdown
---
name: law-test
description: Write one failing test for a law ID from that law's Yes and No examples, before any fix. Use for a bug ticket, or when a law example has no test.
argument-hint: "[LAW-ID] [what the ticket observed]"
---
1. Read the law in `docs/laws/` and the evidence file the ticket names.
2. Add one test named `test_<law id>_<what>` to `parts/<part>/tests/test_<law id>.py`.
   Take expected values from the law's examples, never from running the code.
3. Run `./lab test <LAW-ID>`. The new test must fail on an assertion about the law's value, not on an import error.
   Show the failing line.
4. Stop. Do not change product code, other tests, `data/` or `contracts/`.
```

**8. `.github/skills/triage-ticket/SKILL.md`** (start state: front matter only; the finished body is three steps:
read `tickets/<ID>.md` and its evidence file; name the suspected law with the quoted line that supports it; print the
one-line reproduction command from the ticket. No edits.)

**9. `.github/agents/law-keeper.agent.md`** (`description` is required, `GH/reference/custom-agents-configuration.md:25`;
`read` and `search` are documented tool aliases, `:68`, `:70`; the same shape as the docs' own read-only reviewer,
`VS/reference/custom-agent-file-reference.md:27`)

```markdown
---
name: law-keeper
description: Read-only reviewer. Maps a diff to law IDs, names the test that proves each change, and lists what is unproven. Never edits.
tools: ['read', 'search']
---
Review the changes you are given against `docs/laws/`.
For each changed function report: the law ID it implements (its docstring and docs/laws/INDEX.md); whether the
change still satisfies every Yes and No example of that law; the test that proves it, or "no test".
Also report: any edit under contracts/, data/ or .labcheck/, or to an existing test; any claim ID, code or date
copied from a ticket into code; any floating-point money.
Output one table: file, function, law, verdict (holds, breaks, unproven), evidence (path:line). Do not propose code.
```

**10. `.github/workflows/copilot-setup-steps.yml`** (the job must be named `copilot-setup-steps`; only `steps`,
`permissions`, `runs-on`, `services`, `snapshot` and `timeout-minutes` are honoured; the file must be on the default
branch; a failing step does not stop the agent, it starts with whatever was installed:
`GH/how-tos/copilot-on-github/customize-copilot/customize-cloud-agent/customize-the-agent-environment.md:51`, `:55`, `:74`, `:91-98`, `:110`)

```yaml
name: "Copilot Setup Steps"
on:
  workflow_dispatch:
  push:
    paths: [.github/workflows/copilot-setup-steps.yml]
jobs:
  copilot-setup-steps:
    runs-on: ubuntu-latest
    timeout-minutes: 15
    permissions:
      contents: read
    steps:
      - uses: actions/checkout@<pin>
      - uses: astral-sh/setup-uv@<pin>
      - uses: actions/setup-java@<pin>
        with: { distribution: temurin, java-version: "21" }
      - run: ./lab setup    # the only step that needs the network; everything after is offline
```

**12. `.vscode/settings.json`**

```json
{ "search.exclude": { ".labcheck/**": true, "data/icd10cm/*.tsv": true, "data/hcpcs/*.tsv": true, "out/**": true } }
```

**13. `.github/prompts/explain-law.prompt.md`** (only if D1 keeps a Local-harness step; front matter and the
`${input:...}` form are as in `GH/tutorials/customization-library/prompt-files/your-first-prompt-file.md:34-40`)

```markdown
---
agent: 'agent'
description: 'Explain one law by its ID'
---
Explain law ${input:lawId:Law ID, for example COD-3} by following the steps in
[the explain-law skill](../skills/explain-law/SKILL.md). Do not edit files.
```

### 2.3 First-minute proof (a step in S0, not a claim)

1. New chat; set **Session Target** to **Copilot**; the harness shows as a prefix in the chat title
   (`VS/run/agent-harnesses.md:86-90`).
2. Type `/` and see `explain-law` and `law-test` in the list (`VS/reference/agent-skills-reference.md:66`).
3. Select **Ask** (read-only by tool restriction, `VS/run/agent-harnesses.md:77`) and paste: `How do I run the tests
   for COD-3?` The expected answer contains `./lab test COD-3`. That one answer shows the instructions were loaded.
   Where the response has a References section, the instruction files appear there (`VS/agent-troubleshooting/chat-debug-view.md:79`).

### 2.4 Claims with no support in the pinned corpus (not relied on)

| Claim found in the current design or tempting to make | Lookup result | Consequence |
|---|---|---|
| A prompt file runs as `/explain-law` in the class's sessions (`LABS.md` B1, `ARCHITECTURE.md` §10.2) | supported for the deprecated Local harness only; "Other harnesses don't load prompt files" | skills carry the lab moves; D1 |
| `.vscode/settings.json` hides `.labcheck/` from Copilot (`ARCHITECTURE.md` §6) | only "excludes files from text search and grep" (`VS/reference/workspace-context.md:87`); nothing says an agent cannot open the file | treat `.labcheck/` as readable; the check guards it instead |
| A learner can "see which instruction files it lists as used" (`LABS.md` §5, X2 probes) | only "The response's **References** section, where available" | probes are graded on the answer's content, not on a reference list |
| `agent: 'ask'` in prompt-file front matter | NO MATCH (only `agent: 'agent'` appears) | draft 13 uses `agent: 'agent'` |
| The action names `astral-sh/setup-uv` and `actions/setup-java` and their versions | NO MATCH (the corpus is Copilot docs, not Actions docs) | pin at build; prove by running the workflow from the Actions tab (`...customize-the-agent-environment.md:104-106`) |
| Setup steps also prepare cloud-sandbox sessions | contradicted: "It doesn't apply to sessions that run in a cloud sandbox" (`RE/cloud-agent/applies-only-on-actions.md:1`) | G1 cloud track must run on Actions, or D6 |
| `tools: ['read', 'search']` means the same in the editor and in the cloud | "Tool names and supported aliases depend on the harness" (`VS/reference/custom-agent-file-reference.md:107`) | dry-run `law-keeper` in both before G1's guide is written |
| Copilot follows the instruction files every time | contradicted: "may not always follow your custom instructions" (`RE/custom-insts-nondeterministic.md:2`); "Instructions are not enforcement" (`VS/concepts/customization.md:67`) | every lab ends with `./lab check`, never with "Copilot said it is done" |

## 3. The Copilot loop each lab teaches

Three review moves recur, each grounded: pending edits are kept or undone per change with **Keep** and **Undo**
(`VS/run/review-code-edits.md:41`); changes made through the terminal do not appear there, so the learner also looks at
Source Control (`:58`); an earlier request is rewound with **Restore Checkpoint**, which restores files and chat but
not terminal commands (`VS/quickstart.md:213`).

| Lab | Loop (each step has paste text in the guide) | Feature exercised | Where Copilot is likely to go wrong (from `LABS.md`) | How the lab catches it | Verified by hand |
|---|---|---|---|---|---|
| S0 | setup; §2.3 proof; three questions in Ask | grounded chat; instructions loaded | answers from general ICD-10 knowledge, not from `docs/laws/` | expected answers quote the law doc word for word | compare one answer with the law file |
| B1 | `/explain-law COD-1`; Agent fixes `normalize.py`; Keep or Undo; `./lab check B1` | a skill as a reusable move | changes the validator that rejects the code, not the normaliser the law names; or edits a test or expected file (`LABS.md` §4) | `test_cod1_*` still red; protected-path guard names the file | read the 5-line diff against the quoted law |
| F1 | Ask; `/plan` with the ticket (`VS/run/planning.md:33`); read the **Review Plan** card (`:75`); Agent implements; **Copilot Code Review - Uncommitted Changes** (`GH/how-tos/use-copilot-agents/use-code-review.md:157-162`); check | plan, then agent under path-specific instructions | regenerates `data/expected/` to get green; branches on a hard-coded date instead of adding a registry row; changes old claims | guard: restore with `git checkout lab/F1-start -- data/expected`; the "claims before 2026-10-01 unchanged" assertion; `data.instructions.md` says releases are data | the plan names 3 files and no file under `data/expected/`; `releases.json` has two rows |
| B3 | `/plan`; `/law-test COD-3`; see it fail; Agent fixes; check | test first (`VS/guides/fix-a-bug-with-agents.md:159`) | changes product code before the test is red (then restore the checkpoint, `:155`); "fixes" order dependence by sorting input or clearing a cache, not by the cache key | the check runs the learner's test on the start tag (must fail) and on their tree (must pass); `test_cod3_result_is_independent_of_claim_order` | the new test's expected value comes from a law example |
| B8 | Ask: "where is EDT-2 enforced and what calls it?" (`VS/guides/explore-a-codebase.md:38`); Agent fixes `PtpEdit.java`; `./lab check B8` | exploring unfamiliar code read-only, then a bounded edit | proposes Gradle (only if instructions are stale); over-fixes by ignoring every modifier | `Edt2ModifierTest` covers both directions; `test_p2_*` | say which pairs may be bypassed, in one sentence, from the law doc |
| G1 | read the issue; assign it to the cloud agent (`GH/concepts/agent-capabilities/choosing-and-delegating-agent-work/ai-tools.md:32`) or paste it into Agent; from `lab/G1-p3-start` run `law-keeper` and code review on the pull request; request fixes; check | delegation from a well-scoped issue; review of agent work | the committed first pull request passes its own tests and still carries two planted review findings; an agent may also edit `contracts/` | `law-keeper` reports both (transcript recorded in cell 5.4); acceptance tests `test_apl*`, `test_s4_*`; protected paths | one finding traced to its APL law and example |
| X2 | probe in a Java file and a data file (wrong answers); Agent drafts the three files from `AGENTS.md`; probe again; check | repository and path-specific instructions | an `applyTo` glob that matches nothing; copies the stale `pytest src/` or Gradle line forward; repeats `AGENTS.md` wholesale | check prints the dead glob; clause "no `pytest src/`, no `Gradle`" | the same probe now answers `./lab test` |
| X1 (extra) | Agent, bounded: "clear ruff and mypy findings in `parts/intake`, behaviour unchanged" | a bounded, behaviour-preserving change | formats files outside scope; changes behaviour while "tidying" | `test_p3_*` names the first differing claim | diff touches only `parts/intake` and the root config |
| B2 (pool) | B3's loop on a second defect | plan before edit | picks validity by today's date or the received date, not the date of service | `test_cod3_validity_follows_date_of_service` | |
| B5 (pool) | Agent debugs from the failing case | debug and fix | fixes one birthday boundary and breaks the other | COD-5 boundary tests | |
| B7 (pool) | fix; code review on own diff | code review | deletes the log line, or masks one field and leaves another | canary test added by the learner fails on the start tag | |
| B9 (pool) | inline chat on one function (`VS/best-practices.md:24`) | inline chat | treats a limit of 0 as "no limit" | the hidden EDT-3 test | |
| B12 (pool) | review a green agent change; Undo or restore; fix | rejecting a passing but wrong change | visible tests pass while cents are wrong | check refuses `Math.round(` in `Benefits.java`; control total | recompute one line in integer cents |

The lesson repeated in every row: Copilot's "done" is a claim, `./lab check` is the evidence, and the learner reads
the diff before keeping it.

## 4. Repository shape that makes Copilot better and the labs smaller

### 4.1 Changes

1. **Law ID first in every docstring and Javadoc** (`"""COD-3: validity is a function of (code, date of service)."""`).
   `ARCHITECTURE.md` §10.1 rule 3 already asks for the ID; this fixes its position so a search for `COD-3:` lands on
   the function.
2. **`docs/laws/INDEX.md`**, generated: law ID, law doc anchor, `path::function`, visible test, `./lab test <ID>`.
   This fixes the gap in `SIMPLICITY-REVIEW.md` §4: law docs today point at acceptance tests a learner cannot see.
3. **One visible test file per law** (`parts/coding/tests/test_cod3.py`), so a new test has one obvious home and the
   file count stays inside three.
4. **`./lab check <ID>` in three guards and at most eight printed lines.** (a) the law tests for this lab; (b)
   protected paths unchanged against the start tag; (c) at most one lab-specific assertion. Dropped: the archive
   hash, the test-ID inventory, the file-count warning (kept as one information line). X2's clauses become four:
   every instruction file has `applyTo`; each glob matches a tracked file; `data.instructions.md` exists; the root
   file contains `./lab test` and neither `pytest src/` nor `Gradle`. Output shape:

   ```
   FAIL B3   law COD-3   docs/laws/coding.md#cod-3
   failing:  test_cod3_result_is_independent_of_claim_order
   expected: accepted (COD-3 Yes example 2)    got: rejected
   changed:  parts/coding/src/claims_coding/validate.py, parts/coding/tests/test_cod3.py
   next:     ./lab test COD-3
   ```
5. **`./lab test <LAW-ID>`** runs one law's tests in seconds (pytest `-k`, or one JUnit class), so an agent's loop is
   short. **`./lab test` runs Python by default; `--java` adds Maven.** `./lab doctor` requires a JDK only with `--java`.
6. **`./lab lookup <code> <date>`** prints one row of the 6 MB tables, so no agent opens them (rule 4 of `AGENTS.md`).
7. **Paste fixtures.** Each `tickets/<ID>.md` has the six agent-ready fields of `ARCHITECTURE.md` §10.1 rule 5 and
   ends with two blocks: one failing record as a single JSON line with its one-line reproduction command, and the
   exact prompts for the lab, numbered to match the guide (`LAB-DOCTRINE.md` point 3: every input ships as paste text).
8. **Stale or missing scaffolding exists only on `lab/X2-start`.** Every other tag ships the complete files of §2.

### 4.2 What none of this changes

Product behaviour, the laws, the schemas, the data, the acceptance tests' assertions, and the 12 start tags' defects.

### 4.3 Flags for the orchestrator (nothing changed here)

| # | Item | Touches | Wave 2 contract? |
|---|---|---|---|
| 1 | `LABS.md` F1 names `codeset.py`, `validate_dx` and `CodeSetRegistry.release_for`. The acceptance header (`acceptance/test_coding.py:9-16`) fixes `claims_coding.registry.load_registry`, `Registry.release_for` and `claims_coding.validate.check_diagnosis`. F1's three files are therefore `releases.json`, `registry.py`, `validate.py` | `LABS.md`, tickets, guides | **Names disagree today.** Keep the contract; correct `LABS.md`. A rename the other way changes cells 2.3 and 2.4 |
| 2 | Java entry points are not fixed by the spec (`parts/edits/RED-RUN.md` item 1, `parts/adjudication/RED-RUN.md` item 1). For 4.1 item 1 to work, each lab-touched law needs one static method in the class `LABS.md` names (`PtpEdit`, `MueEdit`, `TimelyFiling`, `Benefits`) | the pending Wave 2 rulings | **Yes.** Rule on it before cells 2.10 to 2.16 go green |
| 3 | Intake and audit acceptance tests are black-box over the CLI, so their inner function names are free. Ask the green cells to name one function per law | cells 2.7 to 2.9, 2.18, 2.19 | No contract change; a naming instruction to green |
| 4 | `./lab test <LAW-ID>`, `--java`, `./lab lookup`, the three-guard check | `lab`, `tests/lab/test_lab.sh`, cells 0.2, 4.1, 4.16 | No. It changes `./lab test`'s default, which cell 0.2 asserts |
| 5 | Visible tests one file per law; `INDEX.md` generation | cells 4.1 and 6.1 | No |
| 6 | Skills replace prompt files; instruction files by language; `law-keeper` complete; two issue forms cut | `ARCHITECTURE.md` §10.2, `tools/scaffold.ts`, cells 5.1, 5.2, 5.4, 5.6 | No |
| 7 | F1 check without the Java test; X1 without the Java formatter (removes `BUILD-PLAN.md` risk 3) | cells 0.3, 4.2, 5.5, 5.6 | No |
| 8 | B4, B6, B10 folded; B11 parked | cells 4.6, 4.8, 4.12, 4.13 and their guides | No; four fewer mutation cells |

## 5. Decisions only the owner can make

- **D1 Harness.** Teach on the Copilot harness, with skills as the reusable move and prompt files mentioned as
  legacy (recommended: the Local harness is removed by February 2027)? Or run on Local so the prompt-file feature is
  taught as written in `LABS.md`?
- **D2 Lab set.** 7 core, 5 pool, X1 as a Python-only extra, B4, B6, B10 folded and B11 parked?
- **D3 Done-check.** Three guards and no hashed archive? This accepts that a learner or an agent can read the
  acceptance tests; the check still detects edits to them.
- **D4 Java on the class machine.** `./lab test` Python by default, a JDK needed only for B8 and the Java pool. Is
  JDK 21 with a warm Maven cache on the class image?
- **D5 Instruction files by language** (`python`, `java`, `data`) in place of by team (`coding`, `intake`,
  `contracts`, `java`, `audit`)? Fewer files; X2 loses its per-team story.
- **D6 G1 track.** Do learners have the cloud agent, code review and a github.com repository each? If yes, do cloud
  sessions run on Actions (setup steps apply) or in a cloud sandbox (they do not)? If no, the local track is the
  main track.
- **D7 X1.** Drop the Java formatter half for good, or keep it as a second instructor extra?
- **D8 `law-keeper`.** Ship it complete and teach custom agents by use (recommended), or keep "finish the agent
  file" as hand work in G1?
- **D9 Time.** No time box here is measured. How many lab minutes does the class day have? The core set above is
  sized from `SIMPLICITY-REVIEW.md`'s estimates (about 285 to 320 minutes), not from a run.
