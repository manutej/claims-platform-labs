# Verification record (repository root)

(`data/VERIFIED.md` is the separate record for the reference-data layer.)

## Wave 0: toolchain pins (2026-12-09)

Versions resolved from the registries on 2026-12-09 and pinned exactly. Maven plugins not listed here
(clean, resources, install) take the defaults of Maven 3.9.11, which the wrapper pins.

| Ecosystem | Item | Pinned | Where |
|---|---|---|---|
| Python | runtime | 3.12 (`>=3.12,<3.13`; built here on 3.12.3) | member `pyproject.toml` |
| Python | uv | 0.11.32 (installed tool) | not pinned in repo |
| Python | uv_build (build backend) | 0.13.13 | member `pyproject.toml` |
| Python | pydantic (runtime) | 2.14.4 | `libs/contract-py/pyproject.toml` |
| Python | pytest | 9.2.0 | root dev group |
| Python | ruff | 0.17.6 | root dev group |
| Python | mypy | 2.4.1 | root dev group |
| Python | jsonschema | 4.26.0 | root dev group |
| Java | release | 21 (JDK 21 installed) | `pom.xml` |
| Java | Maven (wrapper) | 3.9.11, wrapper plugin 3.3.4 | `.mvn/wrapper/maven-wrapper.properties` |
| Java | junit-jupiter | 5.14.5 (latest 5.x; 6.1.3 exists, brief says JUnit 5) | `pom.xml` |
| Java | jackson-databind (runtime) | 2.23.0 | `pom.xml` |
| Java | maven-compiler-plugin | 3.16.0 | `pom.xml` |
| Java | maven-surefire-plugin | 3.6.1 | `pom.xml` |
| Java | maven-jar-plugin | 3.5.0 | `pom.xml` |
| Java | maven-dependency-plugin | 3.11.0 | `pom.xml` |

Transitive Python versions are fixed by the committed `uv.lock`.

Finding: `-DskipTests` in the spec'd setup command leaves surefire's JUnit provider unresolved, so `./mvnw -o verify`
fails offline. `./lab setup` therefore runs `./mvnw -q -B package dependency:go-offline` without `-DskipTests`.

## Wave 0 independent verifier (2026-12-09, clean clone at a2978c8)

PASS for 0.1, 0.2, 0.3, 0.5; 0.4 (class-machine timing) NOT RUN.
`./lab test`: Python 4/4, Java 3/3. `test_lab.sh` 16/16. `bun test tools/` 16/16. Real offline run exit 0, and
`./lab test` under `unshare -rn` exit 0. Planted faults: 1,000-line file in parts/intake -> budget exit 1
("1001 lines, cap 450"); broken Java and Python smoke tests -> `./lab test` exit 1. Test files unchanged since red.
Note: budget lists parts/appeals (cap 400), which does not exist yet; the learner builds it in G1.

## Wave 1 independent verifier (2026-12-09, clean clone at 3fa4324)

PASS for 1.1 (contracts) and 1.3 (fictional IDs, plan tables). acceptance 6/6, contract-java 4/4, `bun test tools/`
36/36, xlang 16/16 byte-equal, `gen-plan --check` clean, budget 364/5000 (contract-py 149/150: no headroom).
Planted faults all red on a value: CON-1 key swap (py), CON-3 rewritten coding status (py `test_contract.py:110`,
java `Con3AppendOnlyTest.java:26`), G-3 real-valid NPI in providers.jsonl. Plan data: no five-digit codes, every fee
code exists, all cents integer.
Gap found and closed by the orchestrator: disabling Java's section refusal left `./lab test` green, because the
cross-language check ran only by hand. `./lab test` now runs `libs/xlang-check/check.sh`; the same plant now exits 1
("FAIL (accepted): CON-3 coded record under the claim schema"); restored, exit 0; `test_lab.sh` still 16/16.
Earlier counts in `acceptance/RED-RUN.md` and the Wave 0 section are snapshots of their time, not current.

## Wave 1 data cells (1.2b, 1.4) independent verifier (2026-12-09, clean clone at 514597a)

FAIL on one plant, now fixed. Counts: `./lab test` green; acceptance + tests/data 33 passed, 2 skipped (no download
cache; reasons stated); `bun test tools/` 75/75; gen-fixtures and gen-plan `--check` clean. Determinism: two seed-1
runs and the committed claims.jsonl share sha256 3cdb1d04...a785. Plants: real-valid NPI in fixtures -> G-3 red;
changed pos.tsv row -> checksum test red; **deleted fixture line -> no test red** (count tests checked generator
output, and `./lab test` ran neither tests/data nor the generator check).
Fix (orchestrator): `tests/data/test_committed_fixtures.py` checks the committed files (236 claims, 12 appeals, one
label per claim); seen red on the same deletion (2 failed), green restored; `./lab test` now also runs tests/data
(58 passed; test_lab.sh 16/16). Amendments to G-3 and the size cap judged cited and within DATA.md §8.

## Data ship gate (2026-12-09)

Three adversarial reviews by agents that built none of the data (spec/DATA-REVIEW-R1..R3.md). R1 HOLD (9 findings),
R2 HOLD (crutches, per-member frequency), R3 HOLD narrowly (pneumococcal repeat). Every finding with a checkable
rule became a test seen red first (tests/data/test_data_review_r1..r3.py), then green with no test edits beyond
the orchestrator rulings recorded in their own commits. Final: acceptance + tests/data 84/84, bun 75/75,
`./lab test` green, determinism and xlang 16/16. Frequency re-check: no clean-vs-clean repeat of any preventive
service; the 5 repeats all involve a planted edge case. R3's reviewer judged no round 4 needed after R3-1.
Still open: reproduce the CMS fetch byte-for-byte from an empty cache (R1 F-14), not run here.

## Wave 2: the five parts (red, rulings, green, fresh verifiers)

Command: `./lab test` (pytest, `./mvnw -o -q verify`, `libs/xlang-check/check.sh`), exit 0. Python 106 passed, 0 failed,
0 skipped; Java 43 run, 0 failed, 0 errors, 0 skipped; xlang 16 of 16 byte-equal. Budget: 1556 of 5000 lines
(intake 177/450, coding 217/650, audit 141/300, edits 263/550, adjudication 407/750).

| Lane | Red (tests) | Green (product) | Fresh verifier, planted faults | Verdict |
|---|---|---|---|---|
| intake | c9756b4, follow-up a3ce2e7 | 9f6d9c3, 7e79575 | 10 of 10 caught; 3 should-fix gaps closed by follow-up tests | PASS |
| coding | 052ad15, follow-up 72555de | phase A 528d121 (F1 start), phase B 6a4794a, ccd677e | round 1: 10 of 12 (FAIL); round 2: 16 of 16 | PASS |
| audit | 7cca4ff, follow-up in f439af7 | ac51ee7, 758422b | round 1: 13 of 16 (FAIL); round 2: 11 of 11 | PASS |
| edits | 65daa47 | 489b43d | 10 of 10 | PASS |
| adjudication | 8f262ee, dc7d0f8 | ddaf0f0, this commit | 9 of 10 (loopback bind missed; test added, seen red) | PASS |

Every green ran with its lane's tests unchanged from the red revision (checked with `git diff` on the test paths).
Rulings: `spec/WAVE2-RULINGS.md` R-1 to R-40 plus the orchestrator notes at its end. Tags `lab/F1-start-candidate`
(528d121) and `lab/F1-solution-candidate` (ccd677e) are local only.

Not verified, and open:
- One coding re-verifier's broad grep touched lines of `spec/MUTATIONS.md`; it reports it used none. Wave 4's
  mutation cells are unaffected, but the next verifier brief should exclude the file from searches.
- `acceptance/test_audit.py::test_aud1` is one large test, so only its first failing check reports (should-fix for wave 5).
- Owner may overrule R-21 (rendering NPI selects the network) and R-25 (column-two by table membership).
- P-3 replay against INT-2's first-duplicate rule is open for wave 3.
- Intake house style (§8) is planted in cell 5.5, not yet.

## Wave 3: seams, global laws, pipeline, goldens (red, rulings, green, fresh verifier, data gate)

Command: `./lab test`, exit 0, at 4df3652. Python 106 passed; acceptance 37 passed; Java ok; xlang 16 of 16 byte-equal.
`bun test` (tools) 86 passed, 0 failed. `bun tools/gen-expected.ts --check`, `gen-plan.ts --check`, `gen-fixtures.ts --check`: all match.

| Step | Commits | Result |
|---|---|---|
| Red: seams S-2/S-3, global G-1/G-4/G-5, pipeline P-1..P-3 | records in `acceptance/RED-RUN-W3-*.md` | seen red on current code or planted faults |
| Rulings | `spec/WAVE3-RULINGS.md` W3-1 to W3-6; ONTOLOGY amended first, in separate commits | |
| Green | 564f11d; Python clock scan e90933f | fresh verifier: 11 of 12 planted faults caught, 5 goldens checked by hand; the miss (Python clock) closed in e90933f, seen red |
| Data review | 36b0256 (HOLD: 2 must-fix) | |
| Data fix | ee427f5; expected-value change 4df3652 (AUD-2 quoted) | deductible test seen red on old generator (14 members over) |
| Data re-review (fresh) | `spec/DATA-REVIEW-W3-R2.md` | **SHIP**: fictional 5, realistic 4, consistent 4, counts 4, teachable 4 |

Not verified, and open:
- Offline `./lab test` skips 2 data checks (no download cache; R1 F-14).
- The goldens prove the pipeline agrees with itself, not that it is right; the hand checks above are the only outside oracle.
- `contracts/examples` were rebuilt by an uncommitted one-off script; no generator or test ties their later-stage sections to the pipeline (re-review should-fix 1).
- Re-review should-fix 2 to 7 (stray `out/plan-APL-2027-0002/`, `zz-retired` date vs claim 109, stale citations at `ONTOLOGY.md:88,164,400`, W3-F-10..12, `units-ceiling` thin) carry to wave 5. `DATA.md` member count corrected (34 at 50000).
- Two verifiers' broad greps touched `spec/MUTATIONS.md`; both report using none of it.
- Owner rulings R-21 and R-25 still open.
