# Simplicity review: claims-platform labs against the owner steer

Reviewer built none of this. Steer under test (`planning/next-gen-labs/DECISIONS.md:48-49`): "not make the labs exceedingly
complex but design it to leverage Copilot from the ground up." Read: LABS.md, ARCHITECTURE.md, ONTOLOGY.md (skimmed),
DATA.md §1, DECISIONS.md, LAB-DOCTRINE.md. MUTATIONS.md not read. Nothing has been run, so every minute below is an estimate.

Fastest-path key: FASTEST = Copilot is the quickest route. EQUAL = about the same as doing it by hand. SLOWER or OPTIONAL = a learner finishes
sooner without the feature, which is a design failure under the steer.

## 1. Per-exercise table (rows from LABS.md:31-47)

"Domain in head" = facts the learner must hold that the repo's law docs and Copilot cannot supply. For most rows this is "none": the laws are in
`docs/laws/` (ARCHITECTURE.md:238-242). Real gaps are noted.

| ID | Min (design -> first-time est.) | Domain in head | Copilot feature taught | Fastest path? | Verdict |
|---|---|---|---|---|---|
| S0 | 15 -> 25 (Copilot sign-in, agent-mode enablement and `./lab doctor` are not budgeted; LABS.md:159) | none | ask over workspace files | FASTEST (beats reading 8 law pages) | KEEP. Add Copilot-ready check to `./lab doctor`; cut five questions to three |
| B1 | 30 -> 30 | none (COD-1 is in the law doc) | prompt file `explain-law` | EQUAL. The prompt file saves one typed sentence; one-file fix is as fast by hand once the law is read (LABS.md:32) | KEEP as the on-ramp. Ticket must say "run `/explain-law COD-1`" verbatim |
| F1 | 60 -> 75 | none, but "which date governs" and "old claims byte-identical" must be understood to review the diff | path-specific instructions steering agent mode | FASTEST for agent mode (3 files, about 40 lines). The instructions part is passive: `coding.instructions.md` is already complete (LABS.md:117-118) | SIMPLIFY: drop the Java `S2CodingToEditsTest` and `./lab run delta` counts from the check (LABS.md:70) so F1 needs no JVM; keep `releases.json` + `codeset.py` + `validate.py` |
| B2 | 35 -> 35 | none | plan mode before any edit | SLOWER. One file, one law; ask then edit beats plan then edit. Same law (COD-3) and file as B3 (LABS.md:34-35) | MERGE with B3 into one exercise "plan, test first, fix", 40 min. Use plan mode only because the fix spans cache and release lookup |
| B3 | 30 -> 35 | none | test-first with `add-law-test` prompt | FASTEST (generating a red test is the Copilot strength) | KEEP, absorbs B2 and B4 |
| B7 | 25 -> 30 | which fields count as "claim content" (G-4) is in the law doc | Copilot code review of own fix | OPTIONAL. Review runs after the fix and adds time. Learner's own diff is unpredictable, so nothing is guaranteed to be found (LABS.md:36,73) | SIMPLIFY: start the review step from `lab/B7-p2-start`, which holds a pre-made diff with one planted flaw. Better: MERGE the review into G1 part 3 and drop B7 from core |
| B8 | 35 -> 45 (Java, Maven offline) | none; NCCI "modifier bypass indicator" is in EDT-2 | agent explores unfamiliar codebase | FASTEST (learner does not know the codebase) | KEEP. The one core Java exercise. `java.instructions.md` is stale until X2 (ARCHITECTURE.md:192) so fix it first or ship it correct for B8 |
| G1 | 75 -> 90 (agent latency 10-25 min, not controlled) | none; APL-1..3 are in `APPEALS-SPEC.md` | cloud agent from an issue, plus custom agent `law-keeper`, plus review of the PR (LABS.md:38, 98) | FASTEST for 400 lines. But this is three surfaces in one row, breaking "one capability" (LABS.md:50) | SIMPLIFY: cut part 1 to filling three fields in the agent skeleton; run the issue while learners do X2; absorb B10 and B7's review |
| X2 | 40 -> 45 | none | repository and path-specific instructions | OPTIONAL. Check is structural (LABS.md:76); the fix is known (replace `pytest src/`, add `applyTo`, add a file). Typing 3 short files by hand is faster than prompting | SIMPLIFY: have the learner ask Copilot to draft from `AGENTS.md`, then prove the effect with the three probe questions (LABS.md:143), graded as "answer cites `./lab test`". Cut checks to 5 (below) |
| X1 | 40 -> 60 | tool config: ruff, mypy, Maven formatter plugin, CODEOWNERS syntax | bounded agent change (p4 only) | OPTIONAL for p1-p3 (config edits; hand is as fast). Only p4 uses an agent (LABS.md:100) | CUT from the core course. Keep as an instructor extra; move CODEOWNERS (5 min) into X2 |
| B4 | 20 -> 20 | none (COD-2 header vs billable) | strengthen weak test with AI | EQUAL to FASTEST | MERGE into B3 (both are test work; LABS.md:41) |
| B5 | 25 -> 25 | none (COD-5 completed years) | debug and fix with agent | FASTEST | KEEP as the single "debug and fix" pool hunt |
| B6 | 25 -> 20 | none | contrast: no instructions in intake | n/a, a demonstration; nothing is graded | MERGE into X2 as the "before" probe (intake has no instructions, ARCHITECTURE.md:190) |
| B9 | 20 -> 15 | none | inline chat on one function | EQUAL (one function; inline chat saves a few keystrokes) | KEEP in pool as a 15-min swap; or CUT if pool is trimmed |
| B10 | 30 -> 30 | none | custom agent `law-keeper` reviewing a diff | OPTIONAL. Reading the one law is as fast; and it uses the same agent G1 builds (LABS.md:45) | MERGE into G1 part 3 (use `law-keeper` on the agent PR) |
| B11 | 20 -> 25 (Java) | none | debug and fix with agent | same capability as B5 (LABS.md:42,46) | CUT. Duplicate of B5, with Java cost |
| B12 | 30 -> 35 (Java) | none | review and revert a passing-but-wrong agent change | n/a, the agent is the problem by design; teaches verification | KEEP in pool. Best single lesson on not trusting a green check |

Totals: design core 345 min (LABS.md:149). My first-time estimate for the same 9 core exercises: 25+30+75+35+35+30+45+90+45 = 410 min, which
does not fit one class day with any lecture time. LABS.md:153 already says the boxes are unproven.

## 2. (a) Five biggest complexity risks and fixes

1. **Too many exercises, each with full ceremony.** Every exercise needs start and solution tags, ticket, evidence, check, catch-up, known failure,
   early-finisher, guide and a literal run (LABS.md:18-19, 173-178). Seven pool exercises appear on no day schedule except "three chosen by the
   instructor" (LABS.md:151). Fix: build 11 (core day below, plus B3-merged, B5, B9, B12, X1 as instructor extra) and park the other 6. This keeps the "fewer, deeper" steer (LABS.md:166).
2. **The done-check is the most complex thing in the repo.** Seven guards: SHA-256 of a hidden tar, test-ID existence, protected paths, file-count warning,
   extra assertions (LABS.md:58-64). X2 alone has 8 clauses incl. "no sentence appears in two files" (LABS.md:76), which is prose grading, contradicting
   LABS.md:143. A false FAIL blocks a learner and violates Doctrine point 3. Fix: three guards only (tests pass, protected paths unchanged against the tag,
   one exercise assertion). Drop the hash, the tar and guard 6. X2 keeps five: `applyTo` present, glob matches a file, `intake.instructions.md` exists,
   root file has `./lab test`, no `pytest src/`.
3. **Two toolchains on every machine.** `./lab test` runs pytest and `./mvnw -o -q verify` (ARCHITECTURE.md:219); `./lab doctor` demands Java 21 (LABS.md:68);
   F1's check runs a Java test (LABS.md:70). Yet LABS.md:164 claims "no Java in the morning". Fix: `./lab test` defaults to Python; `--java` is opt-in
   (B8, X1); F1 compares `coded.jsonl` bytes instead of running JUnit; JDK 21 and a warmed Maven cache go on the class image as a readiness-list item (Doctrine point 7).
4. **G1 depends on things nobody controls.** Cloud agent entitlement, org policy and quota (ARCHITECTURE.md:297-299), a real GitHub repository that DECISIONS.md:46
   says is not created until asked, agent run time, and nondeterministic output held to `mypy --strict` and a 400-line cap (LABS.md:75). The local track
   is the fallback (LABS.md:98), so it is the track that must be proven first. Fix: assign the issue in part 2 (5 min), then learners work X2 while the
   agent runs; part 3 starts from the committed `lab/G1-p3-start` PR so a slow or denied agent never blocks. Relax the cap to a warning.
5. **Five-step method plus harness vocabulary on top of the Copilot learning.** Read, Ask, Plan, Change, Check in every exercise (LABS.md:10-16), plus tags,
   `me/<ID>-<hhmm>` branches, guards and `catchup` (LABS.md:85-91). LABS.md:51 admits exercises use more than one feature. Fix: three steps (Ask, Change, Check);
   Plan only where plan mode is the capability; teach three commands: `./lab test`, `./lab check`, `./lab catchup`.

## 3. (b) Proposed core day: 6 exercises

| # | Exercise | Surfaces covered | Min (est.) |
|---|---|---|---:|
| 1 | S0 (setup, three questions) | ask mode, workspace grounding, instructions files read (`AGENTS.md`) | 25 |
| 2 | B1 | prompt file, edit mode (one-file fix) | 30 |
| 3 | F1 (trimmed) | agent mode, plan step, path-specific instructions in action | 70 |
| 4 | B8 | agent mode on unfamiliar Java, inline explain | 45 |
| 5 | G1 part 1-2 (custom agent skeleton, assign issue to cloud agent), then X2 while it runs, then G1 part 3-4 (review PR with Copilot code review and `law-keeper`) | custom agents, cloud agent from an issue, code review | 30 + 45 + 40 |
| 6 | X2 (inside the G1 wait) | instructions files authored, path-specific `applyTo` | (counted above) |

Surface checklist: ask (1), edit (2), agent (3, 4), instructions files (1, 3, 6), prompt files (2), custom agents (5), cloud agent (5), code review (5). All covered.
Total: 25+30+70+45+30+45+40 = 285 min wall clock; lab time is shorter than the 410-min estimate of the current core, and the agent wait is overlapped
with X2 instead of idle. B3 (35 min, test-first) is the first exercise to add if the owner wants test work; it is the swap for B8 if Java is dropped from day one.

## 4. (c) What makes Copilot's job harder

- **6 MB code tables.** `fy2026.tsv` is 90,751 rows, 6.15 MB; `fy2027.tsv` 90,951 rows (DATA.md:54-55). AGENTS.md tells agents to grep (ARCHITECTURE.md:258) but an agent
  will still open or index them. Fix: ship `./lab lookup <code> <date>` that prints the one row, and list it in `AGENTS.md`.
- **Laws point at tests Copilot cannot see.** Each law's Test field cites `acceptance/test_*.py::...` (ONTOLOGY.md:53, 77, 87) but those live in `.labcheck/acceptance.tar`,
  hidden from search (ARCHITECTURE.md:147, 161). "Show where COD-3 is enforced" has no visible test to land on. Fix: the learner copy of each law names the visible test, and the hidden one only in `.labcheck`.
- **Stale and missing instructions during core exercises.** `java.instructions.md` says Gradle and names a missing package (ARCHITECTURE.md:192, 262); B8 comes before X2 in the schedule
  (LABS.md:149), so Copilot can propose `gradle test` for the one core Java lab. Intake has none (ARCHITECTURE.md:190), and `copilot-instructions.md` carries `pytest src/` (ARCHITECTURE.md:195).
  Those are deliberate for X2 but they hurt B1, B7 and B8 earlier. Fix: ship stale files only on the X2 start tag; correct everywhere else.
- **No single-test command stated.** AGENTS.md is listed as setup, test, check commands (ARCHITECTURE.md:258); a command for one test file or one law is not listed. Agents loop on the full
  `./lab test` (target 90 s, ARCHITECTURE.md:219) after each edit. Fix: add `./lab test <ID-or-law>` and put it in AGENTS.md and `copilot-setup-steps.yml`.
- **Noise that drags agents off task.** Intake has about 30-40 ruff findings and about 25 mypy errors (ARCHITECTURE.md:190); an agent asked to fix B7 may "fix" lint outside scope and trip protected-path or file-count guards (LABS.md:96).
  After X1, `-Xlint:all -Werror` turns Java warnings into build failures (ARCHITECTURE.md:201).
- **Nondeterministic grading.** G1's 400-line cap and strict typing on agent output (LABS.md:75); B3's check runs a learner-written test against the start tag (LABS.md:72); the `law-keeper` check
  inspects tool lists (LABS.md:75). Each can fail a correct learner for reasons unrelated to the law.
- **Cloud agent setup gap.** `copilot-setup-steps.yml` has no JDK at start (ARCHITECTURE.md:269), so the cloud agent cannot run `./lab test` in full; ARCHITECTURE.md:287 claims it can. Fix: `./lab test` default Python-only (risk 3) makes this true.
- **Unverified tool behaviour.** Whether `.vscode/settings.json` hiding keeps `.labcheck/` out of Copilot's context is asserted, not shown (ARCHITECTURE.md:147). Observe it in S0's run.

## 5. (d) Open questions for the owner

1. Build all 17 exercises, or the 11 in risk 1 and park the rest? Parking cuts about a third of the guides and learner runs.
2. Does every learner have Copilot cloud agent, code review and enough premium requests, and may each learner have a GitHub repo (needed for issues and PR review)? Which G1 track is the main one (ARCHITECTURE.md:297-299)?
3. May the done-check shrink to tests, protected paths and one assertion, given that it ends hash verification of the hidden tar (LABS.md:58)?
4. How many lab hours does the class day have? The design assumes 345 min; my estimate for that set is about 410.
5. Is JDK 21 with a warm Maven cache on the class image, or must learners install it? If it is a learner install, B8 should move to a stretch slot.
