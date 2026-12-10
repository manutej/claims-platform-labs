# Claims platform: data

Status: design spec, 2026-12-09. Data law (`CLAUDE.md`, `LAB-DOCTRINE.md` point 4): fictional by construction, no PHI,
no real organisations, identifiers that cannot be valid, realistic and consistent everywhere, adversarial review
before shipping. Licence findings: `research/claims-domain-2026-12/FINDINGS.md` §1 and §2.

Complexity steer applied: learners never fetch, generate or convert data. Everything they need is vendored as plain
text that a person, `grep` and Copilot can all read.

**State on 2026-12-09.** The reference-data layer in §2 is already built and committed by a parallel build thread
(`data/`, `tests/data/`, record in `data/VERIFIED.md`: 21 tests, seen red then green). This document adopts it as
built and specifies what is still missing (§2.3 onwards). Where an earlier draft of this spec differed from what
was built, the built layer wins; the differences are listed in §2.2 for the owner.

## 1. What ships, what does not

| Source | Ships? | Form |
|---|---|---|
| CMS ICD-10-CM FY2026 and FY2027 order files (public domain [S63]) | yes (built) | `data/icd10cm/fy2026.tsv`, `fy2027.tsv`, `fy2026-to-fy2027.tsv` |
| CMS HCPCS Level II, January 2027 ("public use file" [S43]) | yes (built) | `data/hcpcs/hcpcs2027-jan.tsv`: procedure records, one letter plus four digits, no D series |
| Medicare Code Editor v43.1 age lists (federal) | yes (to build) | `data/mce/age_edits.tsv` |
| CMS place-of-service codes [S45, S46] | yes (to build) | `data/pos/pos.tsv` (code and name) |
| HL7 FHIR R4 Claim (CC0 [S50]) | yes, as a shape | field subset, our own example files |
| CPT codes or descriptors [S62] | **no** | fictional procedure codes `ZZ000` to `ZZ999` |
| NCCI PTP rows (AMA click-through [S35, S36, S37]) | **no** | fictional pairs, same columns |
| MUE rows (AMA notice in the file [S39]) | **no** | fictional limits, same columns |
| CARC and RARC lists (X12 [S47, S48]) | **no** | fictional reason codes, same idea (group, code, text) |
| ICD-10-CM tabular XML, ICD-10-PCS, GEMs, Synthea output | no | not needed by any law |
| Anything from the seed repository | no | unlicensed [S77]; ideas only |

Guard: G-3's test fails on any five-digit numeric procedure code or any procedure code outside the two tables.

## 2. Reference data: fetch plan and vendored files

### 2.1 As built

**Fetcher**: `data/fetch/fetch_cms.py`. Typed (clean under `mypy --strict`), standard library only, maintainer-only.
`fetch` downloads to `data/fetch/.cache/` (git-ignored) and pins URL, date, bytes and SHA-256 in `data/SOURCES.json`
on the first fetch; afterwards a different hash is a hard failure (exit 2). `build` writes the tables and pins their
hashes. `verify` checks cache and outputs. A rebuild from the cache is byte-identical (tested).

| Source URL | Bytes | SHA-256 pinned at first fetch (2026-12-09) |
|---|---:|---|
| `https://www.cms.gov/files/zip/2026-code-descriptions-tabular-order.zip` | 2,204,985 | `55a9124a27ca78a4a5c41e1101eda064ec2e08d105ff9e78d1fbd1a83298ef11` |
| `https://www.cms.gov/files/zip/2027-code-descriptions-tabular-order.zip` | 2,208,022 | `91c6c9d1117764ce72375a0f3a5493b1725dafbc1ab283b55799076c9e194965` |
| `https://www.cms.gov/files/zip/january-2027-alpha-numeric-hcpcs-file.zip` | 2,579,021 | `3431c598c98c8a0821c15e1eb558f4db5dc6adbb9a4382e7a5d1e389bf2106dd` |

These three hashes were measured twice, independently, on 2026-12-09 (by the data thread and again while writing
this spec) and agree. They are whole-file hashes; the hashes in `research/.../sources/index.tsv` for the same URLs
are of registered extracts and differ.

| Vendored file | Rows | Size | Columns and rules |
|---|---:|---:|---|
| `data/icd10cm/fy2026.tsv` | 90,751 | 6.15 MB | `code` (no dot), `code_dotted`, `billable` (the order file's flag [S19, S20]), `short_description`. All 74,719 billable rows, plus header rows of length 3, 4 and 6. The 7,435 five-character headers are dropped for size; each is a prefix of a kept billable code, and a dropped header is rejected by COD-2 exactly as a kept one is (not in the billable set) |
| `data/icd10cm/fy2027.tsv` | 90,951 | 6.17 MB | same; 74,879 billable |
| `data/icd10cm/fy2026-to-fy2027.tsv` | 224 | 14 KB | `change` (`added` 190, `deleted` 30, `revised` 4), `code`, `old_text`, `new_text`. Over billable codes. 15 of the 30 deleted codes remain as headers in FY2027 (for example `M722`, `I420`, `D691`); 15 are gone |
| `data/hcpcs/hcpcs2027-jan.tsv` | 8,929 | 0.50 MB | `code`, `short_description`, `added`, `effective`, `terminated`. Every letter series except D (dental codes are the ADA's). 1,364 rows have a termination date. For "active on the date of service" INT-3 uses `added` and `terminated`; `effective` is the date of the row's last change (for example `G0438` shows 2026-01-01) and must not be used as a start date |
| `data/SOURCES.json`, `data/LICENSES.md`, `data/VERIFIED.md` | | 10 KB | pins, licence quotes checked against the captured pages, the red and green run record |

Total about 12.8 MB of plain text (the layer's own test budget is 13 MB). A clone transfers far less because git
compresses it; the build team measures the clone size in wave 0.

Checked against these files while writing this spec (all true): `S72001`, `T360X1` and `A00` are headers in both
years; `S72001A` and `T360X1A` are billable in both; `M722` and `I420` are billable in FY2026 and headers in FY2027;
`M7220`, `M7221`, `M7222` and `I4201` exist only in FY2027; `Z00129`, `Z3800`, `O0900`, `F0390`, `W010XXA`,
`S52501A`, `E1165`, `E119`, `I10`, `Z0000` are billable in both; `G0008`, `G0009`, `G0438`, `G0439`, `G0101`,
`Q0091`, `J0696`, `J1100`, `J3420`, `A4253`, `E0114` are active Level II codes; `C5271` was terminated on 2025-12-31.

### 2.2 Where the built layer differs from this spec's first draft (owner may overrule)

| Point | Built | First draft | Position taken |
|---|---|---|---|
| Fetch tool language | typed Python, standard library | TypeScript under bun | keep the built one: it is typed, tested and needs no extra toolchain. The brief allowed "typed or Java/Python-free" |
| Table form | plain TSV, 12.8 MB | gzip, about 1.4 MB | keep plain text: Copilot and `grep` can read it, which the Copilot-first steer values more than 11 MB |
| ICD headers | lengths 3, 4, 6 kept; length 5 dropped | all kept | keep; no law or example needs a five-character header |
| HCPCS scope | all series but D | A, E, G, J, L, Q, V only | keep; G-3 and INT-3 are written for the built scope |
| Location | `data/icd10cm`, `data/hcpcs` | `data/reference/...` | keep the built paths; the rest of this spec uses them |

### 2.3 Still to build (same fetcher, same pinning, tests first)

| File | Source | Rows | Invariants to assert |
|---|---|---:|---|
| `data/icd10cm/releases.json` | written by hand | 2 | `[{"id":"icd10cm-fy2026","effective":"2025-10-01","file":"fy2026.tsv"}, {"id":"icd10cm-fy2027","effective":"2026-10-01","file":"fy2027.tsv"}]`. Releases are data: CMS has announced 2 new codes for 1 April 2027 and that file is not out yet, so a third row must need no code change. Cell 1.2b asserts the row shape only (keys, ISO date, effective-date order, file vendored); the behaviour is asserted where the loader lives, by COD-3's test in the coding lane, with a temporary three-row file (§7.5) |
| (check only, not vendored) | `https://www.cms.gov/files/zip/april-1-2026-code-descriptions-tabular-order.zip` (2,242,530 bytes, SHA-256 `4fd9d8b37f02ab42827c7e7be30595c005b0cc3a6bae7a515e3f4c86b6918688`, measured) | | its billable set equals the October 2025 file's: 0 added, 0 removed (measured). This is why two releases are enough for dates from 2025-10-01, and the fetcher must keep asserting it. Evidence in a clean clone: the pin `icd10cm-2026-april` in `data/SOURCES.json` carries `check_only: true`, `billable_count: 74719` and `billable_sha256`, which a clean clone compares with the same digest of `fy2026.tsv`; the comparison against the zip itself is a maintainer-only test, skipped with a reason when the cache is absent (§7.4) |
| `data/mce/age_edits.tsv` | `https://www.cms.gov/files/zip/definition-medicare-code-edits-v43-1.zip`, age-conflict section | 3,566 | columns `list`, `code`; four lists (`newborn`, `pediatric`, `maternity`, `adult`) [S22, S23]; `Z3800` newborn, `Z00129` pediatric, `O0900` maternity, `F0390` adult (all four read from the captured copy); every code exists in FY2026 or FY2027. Rows per list: `newborn` 42, `pediatric` 125, `maternity` 2,543, `adult` 856 (counted in the captured copy; a different count from the zip is a finding, not a number to edit). `code` has no dot. No (`list`, `code`) pair repeats. `Z0000` is in the `adult` list |
| `data/pos/pos.tsv` | `https://www.cms.gov/medicare/coding-billing/place-of-service-codes/code-sets` | 52 | columns `code`, `name`; `02`, `10`, `11`, `12`, `19`, `21`, `22`, `23` present. One row per assigned two-digit code on the captured page (52); the 8 "Unassigned" ranges are left out, so `59` and `98` are absent |

The size budget in `tests/data/test_provenance.py` rises only by these three small files (`releases.json`, `age_edits.tsv`, `pos.tsv`): under 200,000 bytes together.

## 3. Fictional plan tables (`data/plan/`)

Every file starts with the comment line `# FICTIONAL. Quillfeather Health Plan is not a real plan. Not CMS, NCCI, MUE or X12 data.`
The plan name is checked against a web search in the adversarial review; if it collides with a real organisation it is changed everywhere by one constant.

| File | Shape (columns) | Rows | Content rules |
|---|---|---:|---|
| `procedures_fictional.csv` | `code, description, effective_date, termination_date` | 40 | `ZZ100` to `ZZ399` and `ZZ900`; descriptions are plain and invented ("office procedure, level 2, fictional"); `ZZ900` is a retired service |
| `ptp_pairs.csv` | `column1, column2, effective_date, deletion_date, modifier_indicator, rationale` (the PTP layout [S38]) | 30 | `ZZ` codes only, so no row can coincide with a real NCCI edit. Must include: (`ZZ120`,`ZZ121`, 2025-10-01, none, 0); (`ZZ130`,`ZZ131`, 2025-10-01, 2026-06-30, 1); (`ZZ140`,`ZZ141`, 2025-10-01, none, 1); (`ZZ150`,`ZZ151`, 2025-10-01, 2025-10-01, 9). No code is both column 1 and column 2 of the same partner |
| `bypass_modifiers.csv` | `modifier` | 4 | `XE`, `XP`, `XS`, `XU` (HCPCS Level II modifiers). The numeric modifier that the OIG reports discuss is described in `docs/laws/edits.md` by citation only |
| `unit_limits.csv` | `code, limit, adjudication_indicator, rationale` (the MUE layout) | 20 | `ZZ` codes only. Must include `ZZ310` (6, 3) and `ZZ900` (0, 1); at least 5 rows with indicator 1 and 5 with 3; one code used in fixtures with no row |
| `fee_schedule.csv` | `code, rate_class, effective_date, fee_cents` | about 140 | every fixture procedure in both classes (`facility`, `nonfacility`); `ZZ120`: 18500 non-facility, 11200 facility; one mid-period fee change (effective 2026-07-01) so G-1 is exercised in pricing |
| `pos_rate_class.csv` | `pos, rate_class` | 8 | `11` nonfacility, `12` nonfacility, `10` nonfacility, `02` facility, `21` facility, `22` facility, `23` facility, `19` facility. Plan rule; fictional |
| `benefits.csv` | `plan_id, network, deductible_cents, coinsurance_bps` | 4 | `QF-STANDARD` in: 50000, 2000; out: 100000, 3500. `QF-PLUS` in: 25000, 1000; out: 50000, 3000. The 3500 row exists so that the G-2 half-cent witness (350 cents) occurs in real fixtures |
| `reason_codes.csv` | `group, code, text, law` | 16 | groups `INTK`, `CODE`, `PLAN`, `MEMB` (ours, not X12's). `INTK-001` identifier, `INTK-002` duplicate, `INTK-003` amount or procedure; `CODE-010` not valid on date of service, `CODE-011` sequence, `CODE-012` age; `PLAN-110` bundled, `PLAN-111` modifier does not bypass, `PLAN-112` units over limit, `PLAN-129` timely filing, `PLAN-130` no price for place of service, `PLAN-131` not covered on date of service, `PLAN-145` above fee schedule, `PLAN-301` appeal out of time; `MEMB-201` deductible, `MEMB-202` coinsurance |
| `appealable_laws.csv` | `law, appealable, evidence_field` | 6 | `ADJ-1` yes `proof_of_receipt_date`; `ADJ-4` yes `coverage_correction`; `EDT-2` no; `EDT-1` no; `EDT-3` yes `units_correction`; `ADJ-2` yes `pos_correction` |
| `members.jsonl` | `member_id, dob, plan_id, coverage_start, coverage_end, date_of_death, deductible_met_cents` | 40 | no names, no addresses; a `sex` field, `F` or `M`, was added by data review R1 (§9); the age and sex edits of COD-5 still ship off. Ages on the fixture dates cover 0, 1, 9, 14, 15, 17, 18, 64, 65, 90; two 29 February birthdays; one date of death; one coverage end inside the fixture period; at least 2 `QF-STANDARD` members have `deductible_met_cents` 100000, so the 3500 bps rate is reached on small lines (§7.8); 36 of the 40 members start with the deductible met (50000), and 4 do not and have one or two claims each (W3-F-1, §10.3) |
| `providers.jsonl` | `npi, network` | 12 | no names. Includes the audit pair `1900000028` and `1900000036` |

## 4. Fixture claims (`data/fixtures/claims.jsonl`)

Generated once by `tools/gen-fixtures.ts` (TypeScript under bun, seeded, deterministic; a build-team tool that does not ship), reviewed, committed. Learners never run it. `bun tools/gen-fixtures.ts --seed <n> --out <dir>` writes exactly three files, `claims.jsonl`, `labels.jsonl` and `appeals.jsonl`; the committed copies are `--seed 1` (shapes: §7.1, §7.2).
236 claims: 200 clean and 36 edge cases. All dates of service lie between 2025-10-01 and 2026-12-05, one date per claim; exactly 110
clean claims fall under FY2026 (before 2026-10-01) and exactly 90 under FY2027.

**The 200 clean claims** pass every law and are paid in whole or in part.

| Property | Rule |
|---|---|
| Diagnoses | 1 to 4 per claim from a curated list of 40 to 60 real codes (distinct codes across the clean claims, inclusive), each checked billable in the release for its date; at least 30 claims carry a 7-character code, at least 8 a placeholder X (`T360X1A`, `W010XXA`), at least 6 a code that is billable in only one release, on a date when it is billable: `M722` before 2026-10-01 on at least 3 claims, `M7221` on or after it on at least 3 (only these two codes count) |
| Procedures | 1 to 3 lines; exactly the 25 HCPCS Level II codes in `fee_schedule.csv` (among them `G0008`, `G0009`, `G0438`, `G0439`, `G0101`, `Q0091`, `J0696`, `J1100`, `J3420`, `A4253`, `E0114`) and exactly its 30 `ZZ` codes, each of the 55 used at least once and no other code |
| Realism | diagnosis and procedure plausibly go together (every claim with `J0696` carries `N390`, `J189` or `L03115`; every claim with `G0438` or `G0439` has `Z0000` first; at least one claim of each kind); each line's billed amount is between 60 and 140 percent, inclusive, of fee times units, the fee being the `fee_schedule.csv` row for the code, the line's rate class and the date of service (one provider charges one amount per unit for a code and rate class, drawn once at 90 to 140 percent of the fee, so about a fifth of the lines are billed under the fee, W3-F-9); reviewed by the adversarial data cell with a clinical-coding checklist |
| Built-in positives | exactly 4 legitimate `RT` and `LT` pairs, each pair two one-line claims that differ only in claim ID and modifier (INT-2); exactly 12 claims from the two audit providers, 6 each (AUD-1; §7.8); exactly 3 claims received exactly on the anniversary (ADJ-1); exactly 6 one-line claims whose coinsurance at 3500 bps lands on a half cent (G-2; the amount is defined in §7.8); lines at POS `10`, `02`, `22` (ADJ-2); a deleted pair billed after its deletion date (EDT-1); a legitimate bypass on an indicator-1 pair (EDT-2); `XU` on `ZZ150` with `ZZ151` after 2025-10-01, which passes because no pair is active (EDT-2); unit totals exactly at a limit (EDT-3) |

**The 36 edge cases**, one row per refusal a law names (every one is refused; a case that passes belongs in the table above):

| Law | Count | Cases |
|---|---:|---|
| INT-1 | 3 | wrong check digit (also the G-4 log canary); leading 3; nine digits |
| INT-2 | 2 | two exact duplicates of clean claims |
| INT-3 | 4 | `"185.005"`; `Z9999`; `G9999X`; `C5271` on 2026-01-15, after its termination on 2025-12-31 |
| COD-2 | 3 | `S72001`, `T360X1`, `A00` |
| COD-3 | 4 | `M722` on 2026-10-01; `I420` on 2026-11-15; `M7221` on 2026-09-30; `I4201` on 2026-08-20 |
| COD-4 | 2 | external cause first; a repeated code |
| COD-5 | 3 | `Z00129` at 18; `Z3800` at 1; `O0900` at 65 |
| EDT-1 | 3 | column two denied (three different pairs) |
| EDT-2 | 2 | `XS` on an indicator-0 pair; `XU` on the indicator-9 pair (`ZZ150`, `ZZ151`) on 2025-10-01, the one day it is active (indicator 9 grants nothing). A column-two denial is labelled `EDT-2` when either line carries a bypass modifier, `EDT-1` otherwise |
| EDT-3 | 5 | three claims from one provider with `ZZ310` over 6 units (one of them 4+4+4 on three lines); `ZZ900` 1 unit; an indicator-1 code over its limit on one line with a second line under it |
| ADJ-1 | 2 | received one day late; received 400 days after |
| ADJ-2 | 1 | POS `98` |
| ADJ-4 | 2 | after date of death; after coverage end |

Design targets for `data/expected/counts.json` (the committed file is produced by running the pipeline; a difference
from these targets is a finding for the data review, not something to edit away): 236 in; 9 intake rejects; 12
coding rejects; 215 claims reach edits, adjudication and audit; 2 audit findings.

`data/fixtures/labels.jsonl` records, per claim ID, which case it is: one line `{"case":...,"claim_id":...}` per claim, `case` being `clean` or the law ID of the edge-case row. It exists for the reviewers and the check
tools. No product code may open it (AUD-1).

`data/fixtures/appeals.jsonl`: 12 appeals covering every row of the APL-2 decision table, both sides of the APL-1
boundary, and one repeated appeal ID (APL-3). Each line is a `contracts/appeal.schema.json` record; 11 distinct IDs, and the 12th line repeats an earlier line byte for byte.

## 5. Identifiers that are guaranteed invalid

**Provider identifiers (NPI-shaped).** The real check digit is Luhn mod 10 over the nine-digit stem with the
constant 24 added (equivalent to the 80840 prefix) [S59, S60]. The lab's `fictional` profile uses the same algorithm
with the constant **27**.

- For a stem with Luhn sum `s`, the real check digit is `(10 - (s + 24) mod 10) mod 10` and the fictional one is
  `(10 - (s + 27) mod 10) mod 10`. They always differ by 3 modulo 10. So an identifier that is valid in the lab is
  never valid as a real NPI, for every stem, with no exceptions and no luck involved.
- Stems start with 1 or 2 (the issued range [S58]), so the format looks right and INT-1's leading-digit rule is exercised.
- Worked values (computed): stem `190000001` real 3, fictional 0, so `1900000010` ships; `190000002` real 1,
  fictional 8, so `1900000028`; `190000003` real 9, fictional 6, so `1900000036`.
- `tools/gen-fixtures.ts` exposes `fictionalNpi(n)`; G-3's test recomputes the real check digit for every NPI-shaped
  value in the repository and fails if any matches.
- `1234567893` (CMS's documented example [S61]) appears once, in the INT-1 unit test for the `production` profile, with a comment.

**Member identifiers.** `ZZM` plus nine digits, twelve characters. It is not nine digits (a Social Security
number) and not the length of a Medicare beneficiary identifier; the adversarial review confirms the second point
against the CMS format page before shipping. Members have no names, addresses, phone numbers or emails.

**Claim and appeal identifiers.** `CLM-2026-000001`, `APL-2027-0001`: ours, sequential.

**Dates of birth.** Present because COD-5 needs them; attached to fictional member IDs only.

**Drugs and devices.** No NDC codes, no manufacturer names. Level II short descriptions name generic substances as CMS prints them.

## 6. Adversarial data review (gate before any lab ships)

A reviewer cell that did not generate the data checks, and records in `data/REVIEW-<date>.md`:

1. G-3 passes; a second, independently written scan agrees (no real-valid NPI, no five-digit procedure code, no name-like field).
2. Every diagnosis and procedure in a clean claim exists and is billable or active in the release for its date; every edge case fails for its stated law and for no other.
3. Consistency: every value used in `ONTOLOGY.md`, `docs/laws/`, the tickets, the fee schedule and the expected files is the same value (script: extract code-formatted tokens from the docs and resolve each against the tables).
4. Realism: a reader with claims experience finds no impossible combination (age against diagnosis list, units against service, place of service against service).
5. Licence: no CPT, no NCCI or MUE row, no X12 code text, no seed-repository content; `data/LICENSES.md` accurate and extended to the fictional tables.
6. The fetcher, run again from an empty cache, reproduces every vendored file byte for byte.

## 7. Rulings on 1.2b/1.4 ASKs (2026-12-09)

Design review of the ASK items in `tests/data/RED-RUN-1.2b-1.4.md` (it lists ten; all ten are ruled, numbered as
there). Lines 1 to 187 keep their numbers, so the `DATA.md:NN` citations in the red tests still point at the right
row; every change above this section is an edit inside an existing line. "Test changes" are for the red cell: the
reviewer edited no test. Tests named `(new)` do not exist yet.

**7.1 Intake input schema.** Ruling: the schema is the new file `contracts/claim-input.schema.json`. It holds the 16
paths of `contracts/FHIR-MAPPING.md` and nothing else (`additionalProperties: false`). It checks shape only: an NPI
is a digit string of any length, a procedure code is any non-empty string, `net.value` is decimal text with any
number of decimals. So all 236 claims validate, the INT-1 and INT-3 edge cases included; the laws reject values, the
schema rejects malformed input. It is not a stage record, has no examples, and is validated in tests with the
`jsonschema` package already pinned in `pyproject.toml`. `item[].diagnosisSequence` is not in it (open owner question
in `FHIR-MAPPING.md`, see 7.11).
Reason: a learner and Copilot need one file that says what an input looks like, and edge cases must be valid inputs.
Lines changed: 111. New file: `contracts/claim-input.schema.json`.
Test changes: `every claim validates against the intake input shape` drops its placeholder assertion and validates
each of the 236 lines against this schema (a `uv run python` call, as the G-3 test does), expecting no errors.

**7.2 Shape of the three files.** Ruling: the red cell's assumptions A1 to A3 are confirmed, with these additions.
All three files sit at the top of `--out` and are the only files there; each is canonical JSON Lines (UTF-8, keys
sorted, no insignificant spaces, final newline; G-5). `claims.jsonl`: one `claim-input` record per line; `id` runs
`CLM-2026-000001` to `CLM-2026-000236` in file order; every line of a claim has the same `servicedDate`; `modifier`
is left out when a line has none. `labels.jsonl`: `{"case":...,"claim_id":...}`, 236 lines in the same order, `case`
is `clean` (200) or one of the 13 law IDs of the edge table (36). `appeals.jsonl`: `contracts/appeal.schema.json`
records; 11 distinct `appeal_id` values, and the 12th line is a byte-for-byte repeat of an earlier one. The §4
tables are built by construction, so they hold for every seed; the committed files are `--seed 1`.
Reason: the smallest shapes that the existing contracts already describe.
Lines changed: 111, 112, 146, 150.
Test changes: `labels.jsonl has exactly one label per claim` also asserts 200 `clean`, 36 others, and that every
other value is a law ID of the edge table. `appeals.jsonl has 12 appeals with one repeated appeal ID` also asserts 11
distinct IDs, the repeated pair identical, and every line valid against `appeal.schema.json`. Add
`the output directory holds exactly the three files (new)`.

**7.3 EDT-2 `XU` case.** Ruling: the split stays 200 clean and 36 edge, and every edge case is a refusal. The `XU`
claim that passes (after the pair's deletion date) moves into the clean set as a named built-in positive. Its place
in the EDT-2 row is taken by `XU` on (`ZZ150`, `ZZ151`) with date of service 2025-10-01, the one day that pair is
active: column two is denied, because indicator 9 grants nothing (ONTOLOGY EDT-2). EDT-2 count stays 2. A column-two
denial is labelled `EDT-2` when either line carries a bypass modifier and `EDT-1` otherwise, as ONTOLOGY's own EDT-2
example does. The counts targets (9, 12, 215, 2) do not move.
Reason: no count changes anywhere, and the "indicator 9 grants nothing" clause gets a fixture it did not have.
Lines changed: 122, 124, 136.
Test changes: `EDT-2 (2): XS on an indicator-0 pair is denied` asserts `rows.length` 2; asserts one claim with both
codes of an indicator-0 pair active on its date and `XS` on either line (the present check `PTP.some(indicator 0)`
is true for any output); asserts one claim with `ZZ150` and `ZZ151`, `XU`, on 2025-10-01. Add
`Built-in positives: XU on ZZ150 with ZZ151 after 2025-10-01 is clean (new)`. The comment under "counts and files"
that leaves the split unasserted goes; 7.2 asserts it.

**7.4 April 2026 equality evidence.** Ruling: two checks. (a) Clean clone: `data/SOURCES.json` pins the April file
in `sources` under the name `icd10cm-2026-april` with `url`, `bytes`, `sha256`, `retrieved`, plus `check_only: true`,
`billable_count: 74719` and `billable_sha256`. The digest is SHA-256 over the billable codes (no dot), sorted
ascending, each followed by a line feed. A clean clone recomputes the same digest from `fy2026.tsv` and requires
equality. (b) Maintainer only: the comparison against the zip, which needs `data/fetch/.cache/`; in a clean clone it
is skipped with the reason "no download cache; run `python data/fetch/fetch_cms.py fetch` to enable this check",
the same pattern as `test_rebuild_from_cached_downloads_is_byte_identical`. The fetcher writes the two billable
fields only from a zip it has parsed; writing them by hand from `fy2026.tsv` would be self-grading.
Reason: a clean clone can prove the vendored table still matches the recorded April set; only a maintainer can prove the record.
Lines changed: 84.
Test changes: `test_april_2026_billable_set_equals_october_2025` keeps its pin assertions, then skips with the
reason above when the zip is absent, and otherwise also checks the recomputed digest against the recorded one. Add
`test_april_2026_recorded_billable_digest_equals_october_2025 (new)`, which never skips. In
`tests/data/test_provenance.py`, `test_sources_json_records_url_date_and_sha256` asserts that the source names equal
its three `URLS` and that every source is over 1,000,000 bytes, and `test_output_checksums_match_sources_json`
asserts that the outputs equal its four `OUTPUTS`: both must be extended for the new sources (the April zip, the
code-editor zip of 1,223,686 bytes (amended 2026-12-09: 654,925 was the research capture's extracted-text size, not the zip; the zip at the same URL, sha256 225669bf…, is 1,223,686 bytes), the place-of-service page) and the new outputs, or they turn red when 1.2b goes green.

**7.5 `releases.json` third row.** Ruling: the shape proxy is the whole of 1.2b's duty. "A third row needs no code
change" is a property of the loader, so it is asserted with COD-3 in the coding lane: write a temporary
`releases.json` with a third row (`effective` 2027-04-01, `file` a copy of `fy2027.tsv`) and require
`registry.release_for("2027-04-01")` to return it with no source change.
Reason: a data cell cannot test code that does not exist; the proxy is honest about what it covers.
Lines changed: 83.
Test changes: none in 1.2b. The coding lane adds the three-row case to
`acceptance/test_coding.py::test_cod3_validity_follows_date_of_service`.

**7.6 Counts written as "about".** Ruling: each is now exact or bounded.

| Count | Was | Now | Oracle for the test |
|---|---|---|---|
| HCPCS Level II codes in clean claims | about 25 | exactly the 25 in `fee_schedule.csv`, each used at least once | `fee_schedule.csv` |
| `ZZ` codes in clean claims | about 30 | exactly the 30 in `fee_schedule.csv`, each used at least once | `fee_schedule.csv` |
| Clean claims by release | about 110 and 90 | exactly 110 before 2026-10-01 and 90 on or after | date of service |
| Distinct diagnosis codes in clean claims | about 60 | 40 to 60, inclusive | the claims |
| `age_edits.tsv` rows | about 3,480 | 3,566: newborn 42, pediatric 125, maternity 2,543, adult 856 | counted on 2026-12-09 in the captured v43.1 text (`research/claims-domain-2026-12/sources/5c2e70174e.txt`); all 3,566 codes are in FY2026 or FY2027 |
| `pos.tsv` rows | about 50 | 52 assigned codes; unassigned ranges left out | counted in the captured page (`sources/33200b12d5.txt`) |

`fee_schedule.csv` stays "about 140" (138 rows as built): no ASK was raised on it.
Reason: the fee schedule already lists the fixture procedures, so "all of them, nothing else" needs no new number to remember.
Lines changed: 85, 86, 112, 113, 119, 120.
Test changes: `Procedures: 1 to 3 lines, the eleven named HCPCS codes present, and ZZ codes used` asserts that the
set of codes used equals the 55 codes of `fee_schedule.csv`. Add `clean claims split 110 and 90 at 2026-10-01 (new)`,
`clean claims use 40 to 60 distinct diagnosis codes (new)` and `every line of a claim has one date of service (new)`.
`test_age_edits_has_the_four_lists_with_the_named_codes` adds the four per-list counts and no repeated pair.
`test_pos_table_lists_the_required_place_of_service_codes` adds 52 rows, unique two-digit codes, `59` and `98` absent.

**7.7 Realism.** Ruling: the fee basis is per unit, as ADJ-2 prices: `0.60 * fee_cents * units <= billed_cents <=
1.40 * fee_cents * units`, both ends inclusive, where the fee is the `fee_schedule.csv` row for the code, the rate
class of the line's place of service, and the latest `effective_date` on or before the date of service. The two
named pairings use shippable codes only. Injection with infection: every clean claim with `J0696` (ceftriaxone
injection, HCPCS Level II) carries `N390`, `J189` or `L03115` (all three billable in both releases, checked).
Preventive visit: every clean claim with `G0438` or `G0439` (the Level II wellness-visit codes) has `Z0000` as its
first diagnosis. At least one claim of each kind. `Z0000` is in the adult age list, so those members are 15 or
older. Every other pairing is judged by the §6 review, not by a test in 1.4.
Reason: one formula that matches the pricing law, and two pairings a learner can read off the tables.
Lines changed: 121.
Test changes: `Realism: billed amounts 60 to 140 percent of the fee for the line's rate class` keeps its ratio check
and adds the two pairing rules with their "at least one" floors.

**7.8 Built-in positives.** Ruling, one per item.
- `RT` and `LT`: exactly 4 pairs. A pair is two one-line clean claims with the same member, rendering NPI, date of
  service, procedure, units and billed amount, one with `RT` and one with `LT`. Two claims, not two lines: INT-2
  compares a claim with lines "already accepted in the batch", so only the two-claim form catches a key that forgets
  the modifier.
- Half cent: exactly 6 one-line clean claims. Member on `QF-STANDARD` with `deductible_met_cents` at least 100000;
  billing and rendering NPI both out of network; `allowed = min(billed_cents, fee_cents * units)`; and
  `(allowed * 3500) mod 10000 = 5000`, which is `allowed mod 20 = 10`. The amount is the allowed amount left after
  the deductible (ADJ-3), which for these members is the allowed amount itself. No other clean claim puts a
  `QF-STANDARD` member with an out-of-network provider. In every claim, billing and rendering NPI are in the same
  network. As built, no `QF-STANDARD` member has met the 100000 out-of-network deductible, so the witness would need
  a line above 500 dollars; §3 now asks for 2 such members.
- Audit providers: 6 clean claims each, billing and rendering NPI the same. Each claim has one line with a
  column-two code billed without its column-one partner, so nothing is denied. `1900000028` carries `XS` on 6 of 6,
  `1900000036` on 1 of 6; the twelve are otherwise the same six claims twice. No other provider reaches either
  AUD-1 threshold.
- Anniversary: exactly 3. The other positives stay "at least one".
Reason: each positive is now a claim a reviewer can find by reading, and each exercises the law in the form the law states.
Lines changed: 106, 122.
Test changes: `Built-in positives: at least four legitimate RT and LT pairs (INT-2 yes case)` contradicts this
ruling: it looks for two lines on one claim; it must look across clean claims and expect exactly 4 pairs.
`Built-in positives: at least 6 lines with 3500 bps coinsurance on a half-cent amount` contradicts it too: it tests
the billed amount of every clean line and ignores plan, network, fee and deductible; it must apply the definition
above and expect exactly 6. `Built-in positives: exactly 12 clean claims from the two audit providers` adds 6 and 6,
the `XS` counts 6 and 1, and no column-one partner. Plan lane: `tools/gen-plan.ts` and `tools/gen-plan.test.ts` gain
the two-member rule of line 106, and `data/plan/members.jsonl` is regenerated.

**7.9 `M722` and "the right side".** Ruling: "right" meant "correct", not "later". A single-release code is one that
is billable in exactly one of the two releases. The six claims use `M722` with a date before 2026-10-01 (at least 3)
and `M7221` on or after it (at least 3). Other single-release codes may appear but do not count.
Reason: two codes are enough to show both directions, and both are already in ONTOLOGY COD-3.
Lines changed: 119.
Test changes: `Diagnoses: at least 6 claims use a code that exists in only one release, M722 before and M7221 after`
adds the floor of 3 on each side.

**7.10 Small conventions.** Ruling: both confirmed. `age_edits.tsv` has no dot in `code`. "Under 0.2 MB" is under
200,000 bytes over three files (`releases.json`, `age_edits.tsv`, `pos.tsv`); the April file is not vendored, and
the growth of `SOURCES.json` is not counted.
Reason: the ICD tables already key on the undotted code.
Lines changed: 85, 88.
Test changes: none (the docstring of `test_new_files_add_under_point_two_megabytes` says four files; it sums three).

**7.11 For the owner.** Not decided here, because the answer is not in the repository.
1. Network for benefits: no law says whether the billing or the rendering NPI selects the `benefits.csv` row. The
   fixtures avoid the question (7.8); ADJ-3 still needs the rule.
2. `lines[].dx`: `claim.schema.json` requires it and the input has no path for it. Until decided, the input schema
   leaves `item[].diagnosisSequence` out.
3. AUD-1 reading: 7.8 takes "column-two lines" to mean lines whose code is column two of any pair, partner present
   or not. Under the other reading the twin's five claims without `XS` are EDT-1 denials and cannot be clean.
4. Going green on 1.2b needs three downloads from `www.cms.gov` (the April zip, the code-editor zip, the
   place-of-service page). The cache here holds only the three files already pinned.

## 8. Orchestrator amendments after green 1.4 (2026-12-09)

1. **G-3 and INT-1.** INT-1 needs a leading-3 NPI; G-3 said every NPI-shaped value starts with 1 or 2. G-3's purpose
   is that no shipped value can be real, and issued NPIs start with 1 or 2 [S58], so G-3 now allows values starting
   3 to 9 and still requires values starting 1 or 2 to fail the real check digit (ONTOLOGY.md G-3 amended).
   A planted real-valid value starting 1 still turns the test red.
2. **Size budget.** The 236 fixtures add 186,731 bytes; `data/` is 13,136,462 bytes. The cap in
   `test_provenance.py` rises from 13,000,000 to 13,500,000. Copilot never opens the large code tables whole
   (`AGENTS.md`: search them with grep), so this does not change the learner's load.
3. **APL-2 law against its example** (dismissed vs upheld for an EDT-2 note) is left for the appeals wave (W5); the
   fixtures supply inputs only and do not assert either reading. Ruled 2026-12-10: dismissed, `PLAN-302`.
4. **INT-1's No example passes the real check.** ONTOLOGY.md INT-1 uses a value that is wrong under the fictional
   profile because it is real-valid. `spec/` does not ship, so G-3 passes today, but the wave 6 cell that writes
   `docs/laws/intake.md` must not copy it: use a value that fails both checks, and G-3 will catch a slip.

## 9. Scenario table and member sex (data review R1, 2026-12-09)

Review: `spec/DATA-REVIEW-R1.md` (F-1 to F-9). The clean claims were random draws, so a pap smear met a prostate exam and a
diabetes code sat on an infant. Two things were added, both generated (`tools/gen-plan.ts`, checked by `--check`):

- **`data/plan/scenarios.csv`** (27 scenarios, at most 8 diagnosis codes per row). Columns: `scenario_id, procedure_code, dx_codes, min_age, max_age,
  sex, pos_codes`; `dx_codes` and `pos_codes` are `|`-separated, `sex` is `F`, `M` or `any`, ages are whole years on the date of
  service. Each row says: this procedure goes with one of these first diagnoses, for a member of this age and sex, at one of
  these places of service (example: `flu-shot,G0008,Z23,1,120,any,11|12|19`). Codes are the 25 vendored HCPCS Level II codes, the
  30 fictional `ZZ` codes (one story per fictional category) and ICD-10-CM codes billable in the release for the date. The same
  scenario id repeats on the rows of its procedures, so a story with two procedures has two rows.
- **`sex` in `data/plan/members.jsonl`**, `F` or `M`, last key of each row (20 and 20). It is what the table's `sex` column is
  checked against. Nothing in the product reads it; it ships off like the COD-5 sex edit.

Rule: a clean claim line is allowed only if one row matches its procedure, the claim's first diagnosis, the member's age and
sex on the date of service, and the line's place of service. `tools/fixtures-gen/` reads the table, draws the first procedure
by least use (so all 55 fee-schedule codes and every curated diagnosis still turn up), and refuses to write a claim that no row
allows. Also changed in the same pass: the fee table (F-6, hand-set Level II fees, no value on more than three codes), the
edge cases (an adult member unless the case needs an age; F-3, F-8), the appeals (a decision never predates its claim; F-7) and
one built-in positive, `example-hip`, the 90-year-old right hip fracture that `contracts/examples/*` and
`acceptance/fixtures/contract/*` are built from (F-1: every shared member, claim and appeal ID resolves in the fixtures).

Data review R2 (`spec/DATA-REVIEW-R2.md`), applied in the same table and generator:
- **`data/plan/scenario_stories.csv`** (`scenario_id,story`): one plain sentence per scenario, generated. Kept out of `scenarios.csv`, which keeps its seven-column header.
- **Once per member** (`tools/fixtures-gen/frequency.ts`): wellness (G0438, G0439), prostate (G0102, G0103) and screening (G0121, G0101, Q0091 and the ZZ screening codes) appear at most once per member on clean claims, never twice on one claim.
- **Walking aids** (E0100, E0105, E0114) carry lower-limb diagnoses only, and no second diagnosis. Cane rows: injury 18+, or knee and hip arthrosis 50+ (M2550 and M5450 dropped). Also: Q0092 only at POS 12, G0009 from age 50, G0101 without Z1231, J1100 from age 40.
- R2-8, R2-9 and R2-10 applied as one-cell changes; R2-7 not applied (the review accepted it).


## 10. Wave 2 rulings that touch this file (2026-12-09)

`spec/WAVE2-RULINGS.md` rules the product-lane ASKs. No data file changed. What it settles here:

- §7.11 item 1 (network): the rendering NPI selects the `benefits.csv` row; an NPI with no row is `out` (R-21). A member has one `deductible_met_cents`, compared with the deductible of the row that applies (R-22).
- §7.11 item 2 (`lines[].dx`): intake writes every diagnosis `seq` on every line (R-37).
- §7.11 item 3 (AUD-1): reading A stands, by table membership alone, whatever the pair's dates (R-25, R-27 to R-31).
- §7.5: the third `releases.json` row in the coding test is `icd10cm-fy2028`, effective 2027-10-01, because the contract's `release_id` pattern refuses any other shape (R-36).
- §3 `reason_codes.csv`: the `law` column names the law that owns the wording; COD-2 refusals use `CODE-010` (R-3). `PLAN-145` is written with law `ADJ-2` (R-19).
- §3 `procedures_fictional.csv`: `effective_date` and `termination_date` are INT-3's `added` and `terminated`; the HCPCS column `effective` is not read (R-9).
- ONTOLOGY ADJ-4's examples now use members `ZZM000000013` and `ZZM000000016` as built (R-23).

### 10.1 Wave 3: the goldens in `data/expected/` (rulings W3-3, W3-5; cells 3.2, 3.4, 3.7)

Six files, all generated, none written by hand. Regenerate and check:

```
./lab run pipeline && bun tools/gen-expected.ts      # rewrite the six files
./lab run pipeline && bun tools/gen-expected.ts --check   # fail if a committed file differs from a fresh run
```

`tools/gen-expected.ts` is a build-side tool like `gen-fixtures.ts` (bun; learners never run it). It reads the `out/`
files that `./lab run pipeline` wrote, and calls `./lab run edits` and `./lab run adjudication` for the appeal claims.
The same code on the same fixtures gives the same bytes; changing a stage or a table means regenerating, then reading the diff.

| File | Shape | Read by |
|---|---|---|
| `coded.jsonl` | the coding stage's output for the batch: 215 coded-claim records, canonical JSON, input order | S-2 (`S2CodingToEditsTest`) |
| `adjudicated.jsonl` | the adjudication stage's output for the batch: 215 adjudicated-claim records, input order | S-4, appeals |
| `readjudicated.jsonl` | the adjudication stage's output for the corrected appeal claims (W3-3), one record per appeal that carries correcting evidence, in appeal order | S-4, appeals |
| `pipeline.jsonl` | every audited claim (215) plus every reject (21), one canonical line each, sorted as text | P-3 |
| `counts.json` | `{"claims_in", "intake": {in, out, rejected}, "coding": {in, out, rejected}, "edits": {in, out, denied_lines}, "adjudication": {in, out, denied_lines}, "audit": {in, out, findings, claims_with_findings}}` | P-1 |
| `control-totals.json` | `{"plan": T, "members": {member_id: T}}` where `T` is `{billed_cents, paid_cents, PLAN_cents, MEMB_cents}` summed over lines | P-2 |

The two JSON files are written with sorted keys and two-space indentation, so a diff reads well. `audit.findings` counts
distinct findings, as AUD-2 says ("A count of findings counts distinct findings"); `audit.claims_with_findings` counts the
claims that carry one. A finding is written on every claim in its evidence, so the same finding sits on several claims: 2
findings, 9 claims with findings. P-1 checks both (review W3-F-2).

**`readjudicated.jsonl` input.** For each distinct appeal in `appeals.jsonl` the generator takes the claim as coding wrote it
and applies the one correction the evidence names: `proof_of_receipt_date` becomes the claim's `received_date`;
`units_correction` becomes the appealed line's `units`, and the line's billed amount shrinks with them, `floor(billed * new_units
/ old_units)`, so the provider is not paid for units it gave up (W3-F-6); `pos_correction` becomes its `pos`;
`coverage_correction` becomes the member's `coverage_end` in a copy of `data/plan` under `out/` (coverage is a plan
table, not a claim field). The corrected claim then runs through the real edits and adjudication stages. An appeal with a
`note` only has nothing to correct and writes no record. This is not the appeals decision (APL-1, APL-2): a dismissed appeal
(APL-0011, day 181) still has a corrected claim, which appeals ignores. Two results to know: claim 145 (APL-0001, the ADJ-1
case) pays 7020 once corrected, because its member has met the deductible (W3-F-4); and claim 210 (APL-0011) stays denied after
the correction, because `units_correction` 2 takes line 1 from 4 units to 2, but the three lines still total 2 + 4 + 4 = 10
units against a limit of 6 (EDT-3 sums across lines; W3-F-5: the earlier value 6 raised line 1 from 4 units and the sentence
"fixes line 1" was wrong, because line 1 was never the one over).

**Counts against the design targets in section 4.** Observed with `./lab run pipeline` after the W3 regeneration (§10.3,
`spec/DATA-FIX-W3.md`). The data fixes of §10.3 changed money and claim numbers, not one count below: the edge cases are
the same 36, so every count in this table is as it was before the regeneration, except the audit row, which now reads 2.

| Count | Design target | Observed | Difference |
|---|---:|---:|---|
| Claims in | 236 | 236 | none |
| Intake rejects | 9 | 9 | none (INT-1 3, INT-2 2, INT-3 4, as in the edge-case table) |
| Coding rejects | 12 | 12 | none (COD-2 3, COD-3 4, COD-4 2, COD-5 3) |
| Claims reaching edits, adjudication, audit | 215 | 215 | none |
| Audit findings | 2 | 2 | distinct findings, as AUD-2 counts them: one `bypass-saturation` (6 claims), one `units-ceiling` (3 claims). `counts.json` also carries `claims_with_findings`, 9: AUD-2 writes each finding on every claim in its evidence, so 6 + 3 placements (W3-F-2) |
| Edit-denied lines | no target | 13 | the 10 edge claims of EDT-1 (3), EDT-2 (2), EDT-3 (5) hold 13 denied lines, because EDT-3 denies every line of the code that is over its limit (8 lines on 5 claims) |
| Adjudication-denied lines | no target | 18 | the 13 above plus ADJ-1 (2), ADJ-2 (1), ADJ-4 (2), one line each. The two denied-line counts are cumulative, not additive: the 13 edit denials are inside the 18 (review W3-F-16) |
| Plan paid, share of allowed | more than half (review W3-F-1) | 79.8 percent | plan paid 19,269.19 of 24,161.45 allowed; the member share of allowed is 4,892.26: deductible 586.29, coinsurance 4,305.97. Before the fix: 36.9 percent (7,475.07 of 20,252.23) |

The audit row no longer differs: both findings are the two the data was built to carry (provider `1900000028`, 6 of 6
column-two claims with `XS`, and three `ZZ310` claims over the limit), and the twin provider `1900000036` stays clean.
`control-totals.json` covers the 215 audited claims only: the 21 rejected claims billed 2,426.86, which is in no total
(review W3-F-16).

### 10.2 Orchestrator amendments after wave 3 green (2026-12-09)

1. **Size budget.** The six goldens in `data/expected/` add about 512 KB; `data/` is 13,644,115 bytes. The cap in
   `tests/data/test_provenance.py` rises from 13,500,000 to 14,000,000. The goldens are read by tests, not by learners.
   After the W3 regeneration (§10.3) `data/` is 13,638,025 bytes, 6,090 fewer; the cap stays at 14,000,000, with the same reason.
2. **Audit findings, 2 against 9.** The §4 target counts *distinct* findings (2). AUD-2 writes each finding on every
   claim in its evidence, so the batch holds 9 finding placements (6 + 3). P-1 conserves records, so it counts the 9
   placements; the §4 target stays at 2 distinct findings. Both numbers are in §10.1's table.
   **Superseded by review W3-F-2 (§10.3 item 2):** `counts.json` now carries both, `findings` 2 and `claims_with_findings` 9,
   and P-1 checks both; the sentence "P-1 counts the 9 placements" no longer holds.

### 10.3 Data fixes after review W3 (2026-12-09)

Review: `spec/DATA-REVIEW-W3.md`. All nine findings F-1 to F-9 are fixed in the generators and the data is regenerated (`bun
tools/gen-plan.ts`, `bun tools/gen-fixtures.ts --seed 1 --out data/fixtures`, `./lab run pipeline`, `bun tools/gen-expected.ts`,
and the contract examples rebuilt from the same output). No law changed. `spec/DATA-FIX-W3.md` has the finding-by-finding record,
the commands and the table of changed expected values. What it settles here:

1. **Members start with the deductible met (F-1).** `members.jsonl`: 36 of 40 members have met their deductible: 34 at `deductible_met_cents` 50000 (the
   `QF-STANDARD` in-network deductible and the `QF-PLUS` out-of-network one); the two half-cent members keep 100000; four members
   (`ZZM000000009` 25000, `ZZM000000014` 0, `ZZM000000023` 40000, `ZZM000000027` 15000) have not met it. ADJ-3 starts every claim
   from the amount left and never carries it (R-22), so each of the four has one or two claims, in network except `ZZM000000009`
   (out of network, where 25000 is left), built so that a member's summed `MEMB-201` never exceeds what is left.
2. **`counts.json`** has `audit.findings` 2 and `audit.claims_with_findings` 9 (F-2, AUD-2).
3. **The claims write some diagnoses dotted or in lower case (F-3):** 30 claims, among them the two the contract examples are
   built from, so COD-1 and S-1 act on visible data. The examples now equal the pipeline's records for those claims.
4. **Appeals (F-4, F-5, F-6):** the first appeal is on a claim of a member who has met the deductible and pays 7020; the day-181
   appeal corrects line 1 from 4 units to 2, and the claim stays over its limit; a units correction scales the billed amount.
5. **Colon checks are in person (F-7):** `zz-screening` is two rows, `Z0000` at `11|10|02|19` and `Z1211` at `11|19`.
6. **Edge claims carry a diagnosis their codes allow (F-8)**, and `ZZ900` has a story (`zz-retired`).
7. **One charge per provider, code and rate class (F-9)**, drawn once at 90 to 140 percent of the fee.
