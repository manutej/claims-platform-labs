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
   Python and Java plus four tools; G1 is five steps (finish an agent file, write and assign an issue, wait for a cloud agent, review its pull request,
   iterate) and needs a github.com repository, cloud-agent and code-review entitlement and Actions, none of which ship
   in the lab pack (`LAB-DOCTRINE.md` point 3).
3. **The done-check is harder to read than the labs.** Seven guards, a hashed archive, and up to eight clauses for
   one exercise (`LABS.md` §3). A learner cannot read that in a minute, and a false FAIL blocks a step.

## 1. Complexity audit

Target per lab: one language, at most 3 hand-edited files, one command, a done-check read in under a minute.
"In head now" is what `LABS.md` §2 and §3 make a first-time learner hold.

| ID | In head now (files; laws in the check; languages; commands) | Not what the lab teaches | Proposed |
|---|---|---|---|
| S0 | 0 files; no law; both toolchains through `./lab doctor`; `setup`, `doctor`, `test`; five questions | JDK install for a morning with no Java; five questions | **Keep.** Three questions. Doctor checks Python only by default (§4.1). Add the deterministic first-minute proof of §2.3. **Session Target and harness are explained here once**; no later guide repeats it |
| B1 | 1 file; COD-1 plus S-1, P-1, P-3 test groups; Python; `check` | three extra law families in the output | **Keep** as on-ramp. Capability becomes "a skill grounds the fix in a law" (finding 1). Check prints COD-1 only |
| F1 | 3 files; COD-3, G-1, S-2, P-3; **Python and Java** (`S2CodingToEditsTest`); `check`, `run delta`; 4 parts, 3 extra assertions | the JVM; the delta counts; two of three assertions | **Simplify.** Python only: replace the Java test with a byte comparison of `coded.jsonl` against the committed expected file. One assertion: claims dated before 2026-10-01 unchanged. `./lab run delta` moves to the early-finisher slot. Two parts, not four: plan, then implement and check. The separate Ask step and the code-review step are cut; the registry stays because it is the feature |
| B2 | 1 file; COD-3; Python; plan mode | same file and law as B3; plan mode is slower than ask-then-edit for a one-file fix (`SIMPLICITY-REVIEW.md` §1) | **Move to pool** as a second repetition of the B3 loop. No change to its tag or check |
| B3 | 2 files; COD-3; Python; a check that runs the learner's test against two trees | nothing; this is the best Copilot lab | **Keep, core.** One capability, test first: red test, then fix. No plan step. B4's "strengthen a weak test" becomes its early-finisher extension |
| B7 | 2 files; G-4 in two languages (`G4LogCanaryTest`); intake's house style and its 30 to 40 lint findings; code review of an unpredictable own diff | Java test; lint noise; a review with nothing guaranteed to find | **Move to pool**, Python test only. It is the one lab that teaches code review, and the Python stand-in for B8 when the class image has no JDK (D4): same explore-then-fix loop on intake, a part the learner has not seen |
| B8 | 1 file; EDT-2, S-3, P-2; Java and Maven; stale `java.instructions.md` | the stale instruction file (it is X2's subject, not B8's) | **Keep**, the one core Java lab, **only if D4 is yes**; otherwise B7 takes its slot. `java.instructions.md` is correct on every tag |
| G1 | 2 hand files plus an agent-written part; APL-1 to 3, S-4, CON-1; Python; github.com; three capabilities; 400-line cap, `mypy --strict`, tool-list inspection | building the custom agent; grading agent output on size and strict types | **Cut to one capability: review an agent-built service against its laws with a custom agent.** Everything is local and ships: the tag `lab/G1-p3-start` (the first agent build, merged as-is, two planted findings), the same change as `ops/G1/first-pr.diff`, and a recorded `ops/G1/law-keeper-run.md` for catch-up. `law-keeper` ships complete. Check: acceptance tests plus `ruff check`; the line cap is a printed warning. Building from the issue (local Agent, or the cloud agent where D6 allows) is the optional extension G1x and gates nothing |
| X2 | 3 files; no law; 8 structural clauses including "no sentence appears in two files" | prose-like grading; typing the files by hand is faster than using Copilot | **Cut to one file, one mechanism, one language:** write the missing `python.instructions.md` (path-specific instructions), drafted by Copilot from `AGENTS.md`. The root file and the Java file ship correct. Four clauses (§4.1). Files by language, not by team (D5). B6 becomes the ungraded "before" probe |
| X1 | 3 files plus tool-written changes; **Python and Java**; ruff, mypy, a Maven formatter, CODEOWNERS | two languages; the Maven offline-plugin risk (`BUILD-PLAN.md` risk 3); only part 4 uses an agent | **Split.** X1 becomes Python only: one root lint and type config, then a bounded agent task to clear intake's findings with behaviour unchanged. Java formatter half dropped. Instructor extra, not core. CODEOWNERS (three rows) is X2's early-finisher item |
| B5, B9, B12 | 1 file each; COD-5 (Python), EDT-3 (Java), ADJ-3 and G-2 (Java) | nothing | **Keep in pool**: debug and fix; inline chat; rejecting a green but wrong change |
| B4, B6, B10, B11 | 1 to 2 files each | B4 repeats B3's test work; B6 grades nothing; B10 is G1's move in Java; B11 is B5 in Java | **Fold** B4 into B3, B6 into X2, B10 into G1; **park** B11 |

Result: **7 core** (S0, B1, F1, B3, B8, G1, X2), **5 pool** (B2, B5, B7, B9, B12), **1 extra** (X1, Python only),
**4 folded or parked** (B4, B6, B10, B11). All four families stay: greenfield G1; brownfield F1; cross-team standards
X2 (and X1); day-to-day B1, B3, B8 and the pool. Java in a core day: B8 only, and B7 replaces it if D4 is no. Every core lab is one language, one capability and at
most 3 hand-edited files (F1: 3; B3: 2; B1, B8, X2: 1; G1: the files the two findings touch). The method shrinks from
five steps to three, **Ask, Change, Check**; only F1 adds Plan. Honest limit: with G1 cut this way, the core greenfield
lab is "finish a new service an agent started", and building from a blank part is optional (D6).

## 2. The Copilot surface the repository ships

### 2.1 File list

| # | File | Read by (pinned docs) | State |
|---|---|---|---|
| 1 | `AGENTS.md` | VS Code Copilot harness as project instructions (`VS/reference/custom-instructions-reference.md:25`, `:124`); cloud agent and code review (`GH/reference/custom-instructions-support.md:39-57` with `RE/ci-support-agents-all.md:1`, `RE/ci-support-ccr-only.md:1`). Local harness reads it only while `chat.useAgentsMdFile` is on (`VS/reference/ai-settings.md:374`) | complete on every tag |
| 2 | `.github/copilot-instructions.md` | repository-wide instructions (`GH/concepts/prompting-and-context/custom-instructions.md:87`, `RE/custom-instructions-about.md:1-3`); needs no front matter (`VS/reference/custom-instructions-reference.md:59`) | complete on every tag |
| 3 | `.github/instructions/python.instructions.md` | path-specific, activated by `applyTo` (`RE/custom-instructions-path.md:4`, `VS/reference/custom-instructions-reference.md:81`, `:118`); also cloud agent and code review unless `excludeAgent` is set (`RE/custom-instructions-path.md:32-43`) | complete; missing only on `lab/X2-start` |
| 4 | `.github/instructions/java.instructions.md` | same | complete on every tag |
| 5 | `.github/instructions/data.instructions.md` | same | complete on every tag |
| 6 | `.github/skills/explain-law/SKILL.md` | project skills live in `.github/skills/` (`VS/reference/agent-skills-reference.md:28`, `GH/reference/customization-cheat-sheet.md:24`); invoked as a slash command (`VS/reference/agent-skills-reference.md:66`, `corpus/vscode-docs/docs/chat/chat-overview.md:37`); work with cloud agent, code review, CLI and VS Code agent mode (`GH/how-tos/copilot-on-github/customize-copilot/customize-cloud-agent/add-skills.md:19`) | complete |
| 7 | `.github/skills/law-test/SKILL.md` | same | complete |
| 9 | `.github/agents/law-keeper.agent.md` | workspace custom agents live in `.github/agents` as `.agent.md` (`VS/reference/custom-agent-file-reference.md:41`); tool limits are applied by the harness (`VS/concepts/customization.md:74`) | complete (D8) |
| 10 | `.github/workflows/copilot-setup-steps.yml` | cloud agent, Actions-run sessions only (`RE/cloud-agent/applies-only-on-actions.md:1`) | complete, Python and JDK |
| 11 | `.github/ISSUE_TEMPLATE/appeals-service.md` | the issue for the optional G1x; an ideal issue has a problem description, acceptance criteria and file hints (`GH/responsible-use/agents.md:281`) | complete |
| 12 | `.vscode/settings.json` | `search.exclude` keeps files out of agent text search and grep (`VS/reference/workspace-context.md:87`) | complete |
| 13 | `.github/prompts/explain-law.prompt.md` | Local harness only (finding 1) | optional, D1 |

Cut from `ARCHITECTURE.md` §10.2: `coding`, `contracts`, `intake` and `audit` instruction files (replaced by 3 to 5),
the `add-law-test` prompt file (replaced by 7), the unfinished `triage-ticket` prompt file (cut; an extension only), `bug-law.yml` and `feature-law.yml` issue
forms (no lab uses them; tickets are files in `tickets/`). Net: 11 files plus one optional, instead of 16, and one mechanism per job. Number 8 is unused.

Not shipped, and why: **chat modes** are the old name for custom agents ("rename them to `.agent.md`",
`VS/reference/custom-agent-file-reference.md:60`), so there is nothing separate to ship. **Hooks** work in the editor (`chat.useHooks` controls hook execution "for Local and Copilot sessions",
`VS/reference/ai-settings.md:370`) and in the CLI and cloud agent (`GH/concepts/customizations/hooks.md:40`). None
is shipped because no lab teaches them; `./lab check` guards the protected paths.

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

**3. `.github/instructions/python.instructions.md`** (patterns are comma-separated, `RE/custom-instructions-path.md:14`, and relative to the repository root, `VS/reference/custom-instructions-reference.md:107`)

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
  push: { paths: [.github/workflows/copilot-setup-steps.yml] }
jobs:
  copilot-setup-steps:
    runs-on: ubuntu-latest
    timeout-minutes: 15
    permissions: { contents: read }
    steps:
      - uses: actions/checkout@<pin>
      - uses: astral-sh/setup-uv@<pin>
      - uses: actions/setup-java@<pin>
        with: { distribution: temurin, java-version: "21" }
      - run: ./lab setup
```

**12. `.vscode/settings.json`**

```json
{ "search.exclude": { ".labcheck/**": true, "data/icd10cm/*.tsv": true, "data/hcpcs/*.tsv": true, "out/**": true } }
```

**13. `.github/prompts/explain-law.prompt.md`** (only if D1 keeps a Local-harness step): front matter `agent: 'agent'`
and a `description`, then one line, `Explain law ${input:lawId:Law ID, for example COD-3}` with a link to the
`explain-law` skill. Both forms are as in `GH/tutorials/customization-library/prompt-files/your-first-prompt-file.md:34-40`.

### 2.3 First-minute proof (a step in S0; every pass condition is something the learner sees, not a model answer)

S0 explains once, and only here: a *harness* is the software that runs the agent, and **Session Target** is where
you pick it. Every lab uses **Copilot**. No later guide mentions either word.

1. New chat. Set **Session Target** to **Copilot** before the first prompt (`VS/run/agent-harnesses.md:57`).
   Pass: the chat title shows the Copilot prefix (`VS/run/agent-harnesses.md:86-90`).
2. Type `/`. Pass: `explain-law` and `law-test` are in the list (`VS/reference/agent-skills-reference.md:66`).
3. Run **Chat: Open Customizations** and select **Instructions** (`VS/agent-troubleshooting/troubleshooting.md:50`).
   Pass: `python`, `java` and `data` are listed with no errors.
4. Not a gate: in **Ask** (read-only by tool restriction, `VS/run/agent-harnesses.md:77`) paste `How do I run the
   tests for COD-3?` and read the answer. Answers vary (`RE/custom-insts-nondeterministic.md:2`), so the guide shows
   one sample and says "yours will be worded differently".

If a pass condition is not met (a setup fault, never the learner's):

- **Wrong prefix in the title.** The target is chosen before the first prompt. Open a new chat and do step 1 again.
- **Skills or instructions not listed.** Run `./lab doctor`: it checks that the 11 files exist, and that each skill's
  `name` equals its folder name (required, `VS/reference/agent-skills-reference.md:63`). Check that the editor has
  the repository root open, not a subfolder. Fix what doctor prints, reload the window, repeat step 2.
- **Still missing.** Carry on. Every skill step in every guide has a paste-text twin in the ticket (§4.1 item 7),
  so no lab blocks on a skill; tell the instructor so the image is fixed.

### 2.4 Claims with no support in the pinned corpus (not relied on)

| Claim found in the current design or tempting to make | Lookup result | Consequence |
|---|---|---|
| A prompt file runs as `/explain-law` in the class's sessions (`LABS.md` B1, `ARCHITECTURE.md` §10.2) | supported for the deprecated Local harness only; "Other harnesses don't load prompt files" | skills carry the lab moves; D1 |
| `.vscode/settings.json` hides `.labcheck/` from Copilot (`ARCHITECTURE.md` §6) | only "excludes files from text search and grep" (`VS/reference/workspace-context.md:87`); nothing says an agent cannot open the file | treat `.labcheck/` as readable; the check guards it instead |
| A learner can "see which instruction files it lists as used" (`LABS.md` §5, X2 probes) | only "The response's **References** section, where available" | X2 is graded by `./lab check` only; probes are ungraded |
| The action names `astral-sh/setup-uv` and `actions/setup-java` and their versions | NO MATCH (the corpus is Copilot docs, not Actions docs) | pin at build; prove by running the workflow from the Actions tab (`...customize-the-agent-environment.md:104-106`) |
| Setup steps also prepare cloud-sandbox sessions | contradicted: "It doesn't apply to sessions that run in a cloud sandbox" (`RE/cloud-agent/applies-only-on-actions.md:1`) | G1x cloud track must run on Actions, or D6 |
| After the setup steps the cloud agent can run `./lab test` with no network (the old comment in file 10) | unverified: nothing in the corpus says so, and the cloud agent runs behind a firewall with an allowlist (`GH/concepts/security-governance-and-network-settings/about-cloud-sandboxes.md:98`) | comment removed; proved or refuted in the D6 dry run before G1x is offered |
| `tools: ['read', 'search']` means the same in the editor and in the cloud | "Tool names and supported aliases depend on the harness" (`VS/reference/custom-agent-file-reference.md:107`) | dry-run `law-keeper` in the editor before G1's guide is written; in the cloud only for G1x |
| Copilot follows the instruction files every time | contradicted: "may not always follow your custom instructions" (`RE/custom-insts-nondeterministic.md:2`); "Instructions are not enforcement" (`VS/concepts/customization.md:67`) | every lab ends with `./lab check`, never with "Copilot said it is done" |

## 3. The Copilot loop each lab teaches

Three review moves recur, each grounded: pending edits are kept or undone per change with **Keep** and **Undo**
(`VS/run/review-code-edits.md:41`); changes made through the terminal do not appear there, so the learner also looks at
Source Control (`:58`); an earlier request is rewound with **Restore Checkpoint**, which restores files and chat but
not terminal commands (`VS/quickstart.md:213`).

| Lab | Loop (each step has paste text in the guide) | Feature exercised | Where Copilot is likely to go wrong (from `LABS.md`) | How the lab catches it | Verified by hand |
|---|---|---|---|---|---|
| S0 | setup; §2.3 proof; three questions in Ask | grounded chat | answers from general ICD-10 knowledge, not from `docs/laws/` | expected answers quote the law doc word for word | compare one answer with the law file |
| B1 | `/explain-law COD-1`; Agent fixes `normalize.py`; Keep or Undo; `./lab check B1` | a skill as a reusable move | changes the validator that rejects the code, not the normaliser the law names; or edits a test or expected file (`LABS.md` §4) | `test_cod1_*` still red; protected-path guard names the file | read the 5-line diff against the quoted law |
| F1 | `/plan` with the ticket (`VS/run/planning.md:33`); read the **Review Plan** card (`:75`); Agent implements; check | plan before a multi-file change | regenerates `data/expected/` to get green; branches on a hard-coded date instead of adding a registry row; changes old claims | guard: restore with `git checkout lab/F1-start -- data/expected`; the "claims before 2026-10-01 unchanged" assertion; `data.instructions.md` says releases are data | the plan names 3 files and none under `data/expected/`; `releases.json` has two rows |
| B3 | `/law-test COD-3`; see it fail; Agent fixes; check | test first (`VS/guides/fix-a-bug-with-agents.md:159`) | changes product code before the test is red (then restore the checkpoint, `:155`); "fixes" order dependence by sorting input or clearing a cache, not by the cache key | the check runs the learner's test on the start tag (must fail) and on their tree (must pass); `test_cod3_result_is_independent_of_claim_order` | the new test's expected value comes from a law example |
| B8 | Ask: "where is EDT-2 enforced and what calls it?" (`VS/guides/explore-a-codebase.md:38`); Agent fixes `PtpEdit.java`; `./lab check B8` | exploring unfamiliar code read-only, then a bounded edit | over-fixes by ignoring every modifier | `Edt2ModifierTest` covers both directions; `test_p2_*` | say which pairs may be bypassed, in one sentence, from the law doc |
| G1 | at `lab/G1-p3-start`, select `law-keeper` and attach `ops/G1/first-pr.diff`; read its table; Agent repairs the findings; `./lab check G1` | a custom agent reviewing agent-written code | the committed first build passes its own tests and still carries two planted review findings | `law-keeper` reports both (recorded in cell 5.4 and shipped as `ops/G1/law-keeper-run.md`, so a different answer on the day blocks nobody); `test_apl*`, `test_s4_*`; protected paths | one finding traced to its APL law and example |
| X2 | ask in a Python file how to run its tests (ungraded "before"); Agent drafts `python.instructions.md` from `AGENTS.md`; ask again; check | path-specific instructions | an `applyTo` glob that matches nothing; copies a stale `pytest src/` line from old habits; repeats `AGENTS.md` wholesale | check prints the dead glob; clause "contains `./lab test`, no `pytest src/`" | the file appears under **Instructions** (§2.3 step 3) |
| X1 (extra) | Agent, bounded: "clear ruff and mypy findings in `parts/intake`, behaviour unchanged" | a bounded, behaviour-preserving change | formats files outside scope; changes behaviour while "tidying" | `test_p3_*` names the first differing claim | diff touches only `parts/intake` and the root config |
| B2 (pool) | B3's loop on a second defect | plan before edit | picks validity by today's date or the received date, not the date of service | `test_cod3_validity_follows_date_of_service` | |
| B5 (pool) | Agent debugs from the failing case | debug and fix | fixes one birthday boundary and breaks the other | COD-5 boundary tests | |
| B7 (pool; core if no JDK) | fix; **Copilot Code Review - Uncommitted Changes** (`GH/how-tos/use-copilot-agents/use-code-review.md:157-162`) | code review | deletes the log line, or masks one field and leaves another | canary test added by the learner fails on the start tag | |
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
3. **One visible test file per law** (`parts/coding/tests/test_cod3.py`): a new test has one obvious home.
4. **`./lab check <ID>` in three guards and at most eight printed lines.** (a) the law tests for this lab; (b)
   protected paths unchanged against the start tag; (c) at most one lab-specific assertion. Dropped: the archive
   hash, the test-ID inventory, the file-count warning (kept as one information line). X2's clauses become four:
   `python.instructions.md` exists; it has `applyTo`; each glob matches a tracked file; it contains `./lab test` and
   not `pytest src/`. Output shape:

   ```
   FAIL B3   law COD-3   docs/laws/coding.md#cod-3
   failing:  test_cod3_result_is_independent_of_claim_order
   expected: accepted (COD-3 Yes example 2)    got: rejected
   changed:  parts/coding/src/claims_coding/validate.py, parts/coding/tests/test_cod3.py
   next:     ./lab test COD-3
   ```
5. **`./lab test <LAW-ID>`** runs one law's tests in seconds; plain `./lab test` is Python, `--java` adds Maven, and
   `./lab doctor` asks for a JDK only with `--java`.
6. **`./lab lookup <code> <date>`** prints one row of the 6 MB tables, so no agent opens them.
7. **Paste fixtures.** Each `tickets/<ID>.md` has the six agent-ready fields of `ARCHITECTURE.md` §10.1 rule 5 and
   ends with two blocks: one failing record as a single JSON line with its one-line reproduction command, and the
   exact prompts for the lab, numbered to match the guide (`LAB-DOCTRINE.md` point 3: every input ships as paste text).
8. **The only incomplete scaffolding is `python.instructions.md`, missing on `lab/X2-start`**. Nothing ships stale, so no earlier lab is steered wrong.

### 4.2 Build dependencies: none of these exists today

The drafts in §2.2 name commands and files that are not built. A shipped file must not name a command `./lab` lacks,
so `tools/scaffold.ts` should assert that, and a lab is not scheduled until its rows are built and seen working.

| Dependency | Today | Owner wave and cell | Labs blocked until it exists |
|---|---|---|---|
| `./lab test <LAW-ID>` and `--java` | `./lab test` runs everything, no argument | W0, cell 0.2 (rework) | all (it is in `AGENTS.md`, the instruction files and both skills); S0 step 4 |
| `./lab lookup <code> <date>` | absent | W0, cell 0.2; data from W1 exists | F1, B2 (and `AGENTS.md` rule 4; delete that rule until it is built) |
| `./lab check <ID>`, three guards | stub: "arrives with wave 4" | W4, cell 4.1; saboteur 4.16 | all |
| `docs/laws/*.md` and `docs/laws/INDEX.md` | absent; `INDEX.md` needs Wave 2's function names | W6, cell 6.1, pulled before W5 | S0, B1 (`explain-law`), B3, G1 (`law-keeper`) |
| one visible test file per law | absent | W4, cell 4.1 | B3 (`law-test` writes there) |
| ticket paste blocks and `ops/<ID>/` evidence | absent | W6, cell 6.2 | all; also the no-skill fallback of §2.3 |
| the 11 files of §2.1; doctor's file checks | absent | W5, cells 5.1 and 5.2; doctor in 0.2 | all |
| `lab/G1-p3-start`, `ops/G1/first-pr.diff`, `ops/G1/law-keeper-run.md` | absent | W5, cells 5.3 and 5.4 | G1 |

Unchanged by this design: product behaviour, the laws, the schemas, the data, the acceptance assertions, the defects.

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
| 9 | `LABS.md` text that still names prompt files or building the agent: §2 rows B1 (`explain-law` prompt file) and B3; §4 early-finisher "B2: finish `triage-ticket.prompt.md`"; §4 G1 "p1 finish the custom agent" and its tags `lab/G1-p2-start`, `lab/G1-p4-start`; §4 X2 parts and its extension; §7 "Scaffolding is part of the work" row | `LABS.md` (its owner), guides | No |

## 5. Decisions only the owner can make

- **D1 Harness.** Teach on the Copilot harness, with skills as the reusable move and prompt files mentioned as
  legacy (recommended: the Local harness is removed by February 2027)? Or run on Local so the prompt-file feature is
  taught as written in `LABS.md`?
- **D2 Lab set.** 7 core, 5 pool, X1 as a Python-only extra, B4, B6, B10 folded and B11 parked?
- **D3 Done-check.** Three guards and no hashed archive? This accepts that a learner or an agent can read the
  acceptance tests; the check still detects edits to them.
- **D4 Java on the class machine.** `./lab test` Python by default, a JDK needed only for B8 and the Java pool. Is
  JDK 21 with a warm Maven cache on the class image? If not, B8 leaves core and B7 (Python) takes its slot.
- **D5 Instruction files by language** (`python`, `java`, `data`) in place of by team (`coding`, `intake`,
  `contracts`, `java`, `audit`)? Fewer files; X2 becomes one Python file and loses its per-team story.
- **D6 G1.** Accept core G1 as "review and repair an agent-built service", fully local? Building from the issue is
  then the optional G1x. Offering G1x on the cloud agent needs, per learner, a github.com repository, cloud-agent and
  code-review entitlement and Actions, plus one dated dry run that answers: do sessions run on Actions (setup steps
  apply) or in a cloud sandbox (they do not); and does `./lab test` pass behind the agent's firewall after setup?
- **D7 X1.** Drop the Java formatter half for good, or keep it as a second instructor extra?
- **D8 `law-keeper`.** Ship it complete and teach custom agents by use (recommended), or keep "finish the agent
  file" as hand work (a second capability in G1)?
- **D9 Time.** No time box here is measured. How many lab minutes does the class day have? The core set above is
  sized from `SIMPLICITY-REVIEW.md`'s estimates (about 285 to 320 minutes), not from a run.

## 6. Owner decisions 2026-12-09

Recorded from the build brief. These settle the open items in §5 for the class and supersede earlier text in this file where they differ.

- **Harness.** GitHub Copilot in VS Code. Learners use an Ubuntu VM, VS Code, and **Copilot Free only**, with the Python and Java extensions.
- **Copilot Free limits.** There is no cloud coding agent, no Copilot code review, and no github.com issue-to-agent. Chat and agent requests are scarce, so each lab is budgeted at 3 or fewer. Agent mode, Ask, inline chat, custom instructions, prompt files and custom agents in VS Code are assumed available. Every Copilot prompt also ships as paste text (`labs/COPILOT-PASTE.md` and each `LAB.md`), and every lab is finishable without a correct Copilot answer.
- **Lab set.** All 17 labs are built: S0, B1 to B12, F1, G1, X1, X2.
- **Done-check.** No hashed acceptance archive. The done-check is `./lab check <ID>`, driven by `labs/<ID>/lab.json`.
- **Reusable moves.** Prompt files (`explain-law`, `law-test`) and the `law-keeper` custom agent, with paste twins. Skills are not shipped.

What this cuts:

| Cut | Where it was | Replacement |
|---|---|---|
| Cloud agent track of G1 (issue to cloud agent, review its pull request) | §2.1 file 10 and 11, D6, `LABS.md` G1 | G1 is built locally in agent mode from the same spec; the issue text is a paste prompt |
| Copilot code review on your own fix | `LABS.md` B7 | chat review of the diff with a paste prompt (the `law-keeper` text in `labs/COPILOT-PASTE.md`) |
| `.github/workflows/copilot-setup-steps.yml` | §2.1 file 10 | none; not shipped, and no lab refers to it |
| `.github/ISSUE_TEMPLATE/appeals-service.md` | §2.1 file 11 | none |
| Skills `explain-law` and `law-test` (§2.1 files 6 and 7) | §2.1 | prompt files of the same names plus paste text |
