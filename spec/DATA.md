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
| `data/icd10cm/releases.json` | written by hand | 2 | `[{"id":"icd10cm-fy2026","effective":"2025-10-01","file":"fy2026.tsv"}, {"id":"icd10cm-fy2027","effective":"2026-10-01","file":"fy2027.tsv"}]`. Releases are data: CMS has announced 2 new codes for 1 April 2027 and that file is not out yet, so a third row must need no code change |
| (check only, not vendored) | `https://www.cms.gov/files/zip/april-1-2026-code-descriptions-tabular-order.zip` (2,242,530 bytes, SHA-256 `4fd9d8b37f02ab42827c7e7be30595c005b0cc3a6bae7a515e3f4c86b6918688`, measured) | | its billable set equals the October 2025 file's: 0 added, 0 removed (measured). This is why two releases are enough for dates from 2025-10-01, and the fetcher must keep asserting it |
| `data/mce/age_edits.tsv` | `https://www.cms.gov/files/zip/definition-medicare-code-edits-v43-1.zip`, age-conflict section | about 3,480 | columns `list`, `code`; four lists (`newborn`, `pediatric`, `maternity`, `adult`) [S22, S23]; `Z3800` newborn, `Z00129` pediatric, `O0900` maternity, `F0390` adult (all four read from the captured copy); every code exists in FY2026 or FY2027 |
| `data/pos/pos.tsv` | `https://www.cms.gov/medicare/coding-billing/place-of-service-codes/code-sets` | about 50 | columns `code`, `name`; `02`, `10`, `11`, `12`, `19`, `21`, `22`, `23` present |

The size budget in `tests/data/test_provenance.py` rises only by these small files (under 0.2 MB).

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
| `members.jsonl` | `member_id, dob, plan_id, coverage_start, coverage_end, date_of_death, deductible_met_cents` | 40 | no names, no addresses, no sex field (the sex edit ships off, COD-5). Ages on the fixture dates cover 0, 1, 9, 14, 15, 17, 18, 64, 65, 90; two 29 February birthdays; one date of death; one coverage end inside the fixture period |
| `providers.jsonl` | `npi, network` | 12 | no names. Includes the audit pair `1900000028` and `1900000036` |

## 4. Fixture claims (`data/fixtures/claims.jsonl`)

Generated once by `tools/gen-fixtures.ts` (TypeScript under bun, seeded, deterministic; a build-team tool that does not ship), reviewed, committed. Learners never run it.
236 claims: 200 clean and 36 edge cases. All dates of service lie between 2025-10-01 and 2026-12-05; about 110
clean claims fall under FY2026 and 90 under FY2027.

**The 200 clean claims** pass every law and are paid in whole or in part.

| Property | Rule |
|---|---|
| Diagnoses | 1 to 4 per claim from a curated list of about 60 real codes, each checked billable in the release for its date; at least 30 claims carry a 7-character code, at least 8 a placeholder X (`T360X1A`, `W010XXA`), at least 6 a code that exists in only one release used on the right side of 2026-10-01 (`M722` before, `M7221` after) |
| Procedures | 1 to 3 lines; about 25 HCPCS Level II codes (among them `G0008`, `G0009`, `G0438`, `G0439`, `G0101`, `Q0091`, `J0696`, `J1100`, `J3420`, `A4253`, `E0114`) and about 30 `ZZ` codes |
| Realism | diagnosis and procedure plausibly go together (an injection code with an infection diagnosis, a preventive visit code with `Z0000`); billed amounts between 60 and 140 percent of the fee; reviewed by the adversarial data cell with a clinical-coding checklist |
| Built-in positives | 4 legitimate `RT` and `LT` pairs (INT-2); 12 claims from the two audit providers (AUD-1); 3 claims received exactly on the anniversary (ADJ-1); 6 lines with 3500 bps coinsurance on amounts ending in a half cent (G-2); lines at POS `10`, `02`, `22` (ADJ-2); a deleted pair billed after its deletion date (EDT-1); a legitimate bypass on an indicator-1 pair (EDT-2); unit totals exactly at a limit (EDT-3) |

**The 36 edge cases**, one row per refusal a law names:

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
| EDT-2 | 2 | `XS` on an indicator-0 pair; `XU` on the indicator-9 row's codes after its deletion date (passes: no active pair, so nothing to bypass) |
| EDT-3 | 5 | three claims from one provider with `ZZ310` over 6 units (one of them 4+4+4 on three lines); `ZZ900` 1 unit; an indicator-1 code over its limit on one line with a second line under it |
| ADJ-1 | 2 | received one day late; received 400 days after |
| ADJ-2 | 1 | POS `98` |
| ADJ-4 | 2 | after date of death; after coverage end |

Design targets for `data/expected/counts.json` (the committed file is produced by running the pipeline; a difference
from these targets is a finding for the data review, not something to edit away): 236 in; 9 intake rejects; 12
coding rejects; 215 claims reach edits, adjudication and audit; 2 audit findings.

`data/fixtures/labels.jsonl` records, per claim ID, which case it is. It exists for the reviewers and the check
tools. No product code may open it (AUD-1).

`data/fixtures/appeals.jsonl`: 12 appeals covering every row of the APL-2 decision table, both sides of the APL-1
boundary, and one repeated appeal ID (APL-3).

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
