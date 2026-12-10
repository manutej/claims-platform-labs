# Claims platform: the laws, as an ontology

Status: design spec, 2026-12-09, amended the same day by `WAVE2-RULINGS.md` (rulings R-1 to R-40; law IDs unchanged). Nothing here is built yet. Every example value below was either measured on
2026-12-09 from the CMS files named in `DATA.md` or is fictional by construction; nothing is taken from the seed repo.

Read this as a tree of depth 3, never as a flat list:

```
G  global laws (hold in every part, in both languages)
├─ CON  the shared contract            (JSON Schema; Python and Java both prove it)
├─ INT  intake          Python         parts/intake
├─ COD  coding          Python         parts/coding      <- most of the morning is here
├─ EDT  edits           Java           parts/edits
├─ ADJ  adjudication    Java           parts/adjudication
├─ AUD  audit           Python         parts/audit
└─ APL  appeals         Python         parts/appeals     <- does not exist at the start; learners build it
S  seam laws (two neighbouring parts composed)
P  whole-pipeline laws (all parts composed)
```

Counts: 29 laws (6 global, 3 contract, 20 part-local, of which 3 belong to the part learners build) and 7
compositions (4 seams, 3 pipeline) that add no new rule, only a proof that existing laws hold together. The budget
in `ARCHITECTURE.md` §9 caps the laws at 30. A new law needs a rule source, one positive and one negative example,
and a test seen red; to add one above the cap, another must be removed.

How each law is written:

- **Law**: the statement.
- **Why**: the rule source. `[S n]` is a span in `research/claims-domain-2026-12/spans.jsonl`; "plan rule" means the
  fictional plan chose it and no outside source governs.
- **Yes / No**: one accepted and one refused example with concrete values. Diagnosis codes are written undotted, as stored.
- **Test**: the acceptance test that proves it. `py:` is a pytest node under `acceptance/`, `java:` a JUnit 5 method.
- **Owner**: the language and part that must keep it.

Learner copy: `docs/laws/<part>.md` in the lab repository is generated from this file (one page per part) so Copilot
can ground its answers in the repository. This file deliberately names no planted defect; that mapping lives only in
`MUTATIONS.md`, which never ships to learners.

Reference tables used in examples: ICD-10-CM FY2026 (in force 2025-10-01 to 2026-09-30, billable set unchanged by the
April 2026 release, measured) and FY2027 (from 2026-10-01). Fictional plan: Quillfeather Health Plan.

---

## G. Global laws

### G-1 The date of service governs every table lookup
- **Law**: every reference lookup (diagnosis code set, edit pairs, unit limits, fee schedule, member coverage) is keyed
  by the line's date of service (DOS). No decision reads the system clock. The same input gives the same output on any day.
  One stated exception: AUD-1's "column-two code" is membership in a column of `ptp_pairs.csv`, whatever the pair's dates,
  because that rule profiles billing and decides no payment.
- **Why**: CMS scopes each release to encounter dates, "for patient encounters occurring from October 1, 2026" [S15, S16];
  FY2027 "replaces" the earlier release [S64]; edit files change quarterly [S30, S34].
- **Yes**: `M722` on DOS 2026-09-30 is judged against FY2026 whether the run happens in 2026 or 2031.
- **No**: a run on 2026-12-09 that judges that same line against FY2027 because "that is the current set".
- **Test**: `py: acceptance/test_global.py::test_g1_output_is_independent_of_run_date` (run date forced to 2031-01-01,
  output bytes equal); `java: G1NoWallClockTest.fixedClockDoesNotChangeOutput`.
- **Owner**: all parts, both languages.

### G-2 Money is integer cents
- **Law**: every amount is a whole number of cents in a field named `*_cents`. No float or double ever holds an amount.
  Percentages are basis points. The only rounding point is `Money.pct(cents, bps)`, which rounds half up.
  For every line: `billed_cents = paid_cents + sum(adjustments[].amount_cents)`.
- **Why**: binary floating point cannot represent most cent values; a remittance must balance to the cent (author-derived
  bug class, no public incident cited; FINDINGS §5 labels it so).
- **Yes**: 350 cents at 3500 bps gives 123 (122.5 rounds half up).
- **No**: `Math.round(350 * 0.35)` gives 122 in IEEE double arithmetic (measured), and `(long)(1013 * 0.2)` gives 202 where the law gives 203.
- **Test**: `java: G2MoneyTest.pctRoundsHalfUpInIntegerArithmetic`; `py: acceptance/test_pipeline.py::test_g2_every_line_balances`.
- **Owner**: contract (field types), Java adjudication (arithmetic), Python intake (decimal text to cents).

### G-3 No shipped identifier or code can be real
- **Law**: every NPI-shaped value in the repository either starts with 1 or 2 and fails the real NPI check digit, or
  starts with 3 to 9, outside the issued range [S58] (amended 2026-12-09 so INT-1's leading-3 case can ship); every member
  ID matches `^ZZM[0-9]{9}$`; every procedure code is either in the vendored HCPCS Level II table (`^[A-CE-V][0-9]{4}$`, no D series)
  or fictional (`^ZZ[0-9]{3}$`). No five-digit numeric procedure code appears anywhere.
- **Why**: repository data law (`CLAUDE.md`); the real check digit is Luhn with constant 24 [S59, S60]; issued NPIs start
  with 1 or 2 [S58]; CPT content needs an AMA licence [S62]; Level II codes are a letter plus four digits [S41].
- **Yes**: `1900000010` (the real check digit for that stem is 3; see `DATA.md` §5), `ZZM000000042`, `G0008`, `ZZ120`.
- **No**: `1234567893` in a fixture (it passes the real check; it is CMS's documented example [S61] and may appear only
  inside the validator's own unit test), or any code shaped `[0-9]{5}`.
- **Test**: `py: acceptance/test_global.py::test_g3_no_shipped_identifier_is_real` (walks every tracked file).
- **Owner**: data; enforced from Python.

### G-4 Logs carry IDs and law IDs, never claim content
- **Law**: a log line may contain `claim_id`, line number, stage, law ID and counts. It never contains a member ID, date
  of birth, diagnosis code, provider identifier or raw payload.
- **Why**: a diagnosis next to a member identifier is protected health information even in a test system; habits taught
  here carry to production (author-derived bug class, no public incident cited).
- **Yes**: `WARN intake reject claim_id=CLM-2026-000131 law=INT-1`.
- **No**: `WARN intake reject INT-1: {'member_id': 'ZZM000000042', 'dob': '2007-12-20', 'diagnoses': ['E1165'], ...}`.
- **Test**: `py: acceptance/test_global.py::test_g4_canary_values_never_reach_logs`; `java: G4LogCanaryTest.canaryAbsentFromLogs`.
- **Owner**: all parts.

### G-5 A stage is a pure, repeatable function
- **Law**: stage output depends only on the input record and the reference tables. Output order equals input order. JSON
  is written canonically (UTF-8, keys sorted, no insignificant spaces, one record per line). Running a stage on the
  same input twice gives identical bytes. "Input record" is one claim for coding, edits and adjudication, which never look
  at another claim. Intake (INT-2) and audit (AUD-1) read the whole input file of one run; they are pure functions of that file.
- **Why**: CMS withdraws edits and reprocesses the affected claims [S40]; reprocessing is only safe when it is repeatable.
- **Yes**: `./lab run pipeline` twice gives the same SHA-256 for every output file.
- **No**: a stage that iterates a hash set and so emits findings in a different order on the second run.
- **Test**: `py: acceptance/test_global.py::test_g5_two_runs_are_byte_identical`; `java: G5TwoRunTest.twoRunsAreByteIdenticalInInputOrder` (adjudication).
- **Owner**: all parts.

### G-6 Every refusal names its law, and nothing is dropped
- **Law**: each rejected claim and denied line carries the ID of the law that caused it and one reason code from
  `data/plan/reason_codes.csv`; each audit finding carries its law ID and rule (findings decide no payment, so they
  take no reason code; wave 3 ruling W3-5). For every stage, records in = records out + records in `rejects.jsonl`.
  A refused claim is written only to the rejects file, never to the stage's output. The `law` on the record is the
  authority; the table's `law` column names the law that owns each code's wording (COD-2 refusals share `CODE-010`
  with COD-3). No adjustment with amount 0 is written.
- **Why**: OIG traces overpayments to edits that were missing or "not working properly" without anyone noticing [S71, S73];
  a decision nobody can trace cannot be reviewed or appealed.
- **Yes**: 236 claims in; 227 out of intake plus 9 rejects, each reject with `law` and `reason`.
- **No**: 236 in, 227 out, no rejects file; or a denial with `law: null`.
- **Test**: `py: acceptance/test_pipeline.py::test_g6_conservation_and_law_on_every_refusal`.
- **Owner**: all parts.

---

## CON. The shared contract (`contracts/`)

### CON-1 The schema is the only definition of a record
- **Law**: every record a stage writes validates against that stage's JSON Schema (draft 2020-12,
  `additionalProperties: false`). Python models and Java records are checked against the same golden examples in
  `contracts/examples/`; each side must read every example and write it back byte-identically.
- **Why**: two languages share one data shape; a field that one side renames must fail in one obvious place.
- **Yes**: `contracts/examples/adjudicated-claim.01.json` round-trips through `claims_contract` and through `lab.claims.contract`.
- **No**: Java writes `paidCents`; the schema says `paid_cents`; the round trip differs and the example no longer validates.
- **Test**: `py: acceptance/test_contract.py::test_con1_examples_validate_and_round_trip`; `java: Con1RoundTripTest.everyExampleRoundTrips`.
- **Owner**: contract, proved in both languages.

### CON-2 One written form per value
- **Law**: diagnosis and procedure codes are stored upper-case with no dot; dates are `YYYY-MM-DD`; money is integer
  cents; modifiers are a sorted array of two-character strings; the original text is kept beside the canonical form
  as `raw` and is never rewritten.
- **Why**: CMS code files carry codes without dots, "Dots are not included" [S21]; a 7th character must stay in the
  7th position [S4].
- **Yes**: `{"raw": "s72.001a", "code": "S72001A"}`.
- **No**: `{"code": "S72.001A"}` (dot stored) or a record that overwrites `raw`.
- **Test**: `py: acceptance/test_contract.py::test_con2_canonical_forms`; `java: Con2CanonicalFormTest.canonicalForms`.
- **Owner**: contract.

### CON-3 Stages append; they never rewrite
- **Law**: a stage adds exactly one top-level section (`coding`, `edits`, `adjudication`, `audit`) and leaves every
  earlier section byte-identical. `schema_version` is `MAJOR.MINOR`; a new optional field raises MINOR, anything else
  raises MAJOR and changes the examples in the same commit.
- **Why**: audit and appeals must see what each earlier stage actually decided.
- **Yes**: the `coding` section of an adjudicated record equals the `coding` section the coding stage wrote.
- **No**: adjudication "fixes" a diagnosis code in place before pricing.
- **Test**: `py: acceptance/test_contract.py::test_con3_earlier_sections_unchanged`; `java: Con3AppendOnlyTest.earlierSectionsUntouched`.
- **Owner**: contract, proved in both languages.

---

## INT. Intake (Python)

### INT-1 A provider identifier must pass its check digit
- **Law**: an NPI is ten digits, starts with 1 or 2, and its tenth digit equals the Luhn check digit computed over the
  first nine with the profile constant added. The production profile uses 24. The shipped `fictional` profile uses 27,
  which makes every identifier valid in the lab invalid in the real world (proof in `DATA.md` §5). Both the billing
  and the rendering NPI of a claim are checked.
- **Why**: NPI format and check digit [S57, S58, S59, S60].
- **Yes**: profile `fictional`: `1900000010` accepted. Profile `production` (unit test only): `1234567893` accepted [S61].
- **No**: profile `fictional`: `1900000020` rejected with `INT-1` (wrong check digit: the fictional digit for that stem is 8 and the real one is 1, so the value fails both checks); `3900000016` rejected (leading 3, check digit otherwise right); `190000001` rejected (nine digits).
- **Test**: `py: acceptance/test_intake.py::test_int1_check_digit_is_enforced`.
- **Owner**: Python, intake.

### INT-2 A duplicate is the same service, not merely the same code on the same day
- **Law**: the duplicate key of a line is (member ID, rendering NPI, DOS, procedure code, sorted modifiers, units,
  billed cents). A claim is rejected as a duplicate only when every one of its lines matches the key of a line
  already accepted in the batch. The batch is the input of one run; among duplicates the claim with the lowest claim ID is kept,
  whatever the input order (wave 3 ruling W3-1).
  The billing NPI is not in the key.
- **Why**: OIG found duplicate professional claims paid because "CMS did not have claim system edits to prevent and detect"
  them [S72, S73]; the opposite failure rejects a legitimate second side.
- **Yes**: `ZZ120` with modifier `RT` and `ZZ120` with `LT`, same member and day: both accepted.
- **No**: a second claim with identical member, provider, day, `ZZ120`, `RT`, 1 unit, 18500 cents: rejected with `INT-2`.
- **Test**: `py: acceptance/test_intake.py::test_int2_duplicate_key_includes_modifier_and_provider`.
- **Owner**: Python, intake.

### INT-3 Amounts and procedure codes are checked against tables, not shapes
- **Law**: a billed amount arrives as decimal text with at most two decimals and is converted to cents exactly; a
  procedure code is accepted only if it is in `data/hcpcs/hcpcs2027-jan.tsv` or `procedures_fictional.csv` and active on
  the DOS (on or after `added`, and not after `terminated`; both ends inclusive, an empty `terminated` never ends).
  In `procedures_fictional.csv` those two columns are named `effective_date` and `termination_date`. The HCPCS
  table's own `effective` column is the date of the row's last change and is not read.
- **Why**: Level II codes are a letter plus four digits, but shape alone does not make a code real or active [S41, S42];
  JSON numbers parsed as floats corrupt cents (G-2).
- **Yes**: `"185.00"` becomes 18500; `G0008` accepted.
- **No**: `"185.005"` rejected; `G9999X` and `Z9999` rejected with `INT-3` although `Z9999` has the Level II shape;
  `C5271` on 2026-01-15 rejected (terminated 2025-12-31).
- **Test**: `py: acceptance/test_intake.py::test_int3_amounts_exact_and_codes_from_table`.
- **Owner**: Python, intake.

---

## COD. Coding (Python)

Order: a claim's date of service for coding is its earliest line DOS. Checks run in law order (COD-2 and COD-3 over the
diagnoses by `seq`, then COD-4, then COD-5 by `seq`); the first refusal rejects the claim with that one law.

### COD-1 Canonicalise a code without losing a character
- **Law**: `normalize(raw)` trims, upper-cases and removes one dot. It removes nothing else and never shortens. A valid
  code is 3 to 7 characters; a placeholder `X` and a 7th character are data. Text of any other length is returned
  as it is and is billable in no release, so COD-2 refuses it (wave 2, coding ASK 7).
- **Why**: "Codes may be 3, 4, 5, 6 or 7 characters" [S1]; "the X must be used" [S3]; a code with an applicable 7th
  character "is considered invalid without" it [S2, S4].
- **Yes**: `s72.001a` gives `S72001A`; `T36.0X1A` gives `T360X1A`; `W01.0XXA` gives `W010XXA`.
- **No**: `S72.001A` giving `S72001` (shortened) or `T36.0X1A` giving `T3601A` (X removed).
- **Test**: `py: acceptance/test_coding.py::test_cod1_seventh_character_and_placeholder_preserved`.
- **Owner**: Python, coding.

### COD-2 Only billable codes are valid
- **Law**: a diagnosis code is valid only if the release table has it with `billable` = 1 (the order file's flag). A
  header (flag 0) is rejected even when it is in the table. Refusal ID: a code that is not billable in the release in
  force on the DOS is refused with `COD-2` when it is billable in no release listed in `releases.json`, and with `COD-3`
  when it is billable in another one (the code is real; the date is wrong). Both use reason `CODE-010`.
- **Why**: flag 0 is "not valid for HIPAA-covered transactions" [S19, S20]; "only codes are permissible, not categories or
  subcategories" [S5]; a code not on the list "is assumed to be invalid" [S25].
- **Yes**: `S72001A` (flag 1, both years), `E1165`.
- **No**: `S72001` and `T360X1` (flag 0, both years, measured) rejected with `COD-2`.
- **Test**: `py: acceptance/test_coding.py::test_cod2_header_codes_are_not_billable`.
- **Owner**: Python, coding.

### COD-3 Validity is a function of (code, date of service)
- **Law**: the release is chosen by `registry.release_for(dos)`, where a release is in force from its effective date
  until the next release's. Releases are rows in `releases.json`, not code. Every cache is keyed by release (its ID or
  its table file), never by code alone.
  The result is the same whatever order claims arrive in. A DOS before the first release's effective date has no
  release: `release_for` returns `None` and the code is refused with `COD-3`.
- **Why**: [S15, S16, S64]; measured FY2026 to FY2027 difference: 190 billable codes added, 30 removed.
- **Yes**: `M722` on 2026-09-30 valid (FY2026, flag 1). `M7221` on 2026-10-01 valid (FY2027).
- **No**: `M722` on 2026-10-01 rejected with `COD-3` (FY2027 makes it a header; it is billable in FY2026). `M7221` on
  2026-09-30 rejected with `COD-3` (not yet in the set; billable in FY2027). `S72001` on either date is `COD-2`: billable in neither.
- **Test**: `py: acceptance/test_coding.py::test_cod3_single_release_form` (one release table at a time; build step 2.3);
  `py: acceptance/test_coding.py::test_cod3_validity_follows_date_of_service`;
  `py: acceptance/test_coding.py::test_cod3_result_is_independent_of_claim_order` (both need the registry; step 2.4).
- **Owner**: Python, coding.

### COD-4 Sequence and uniqueness
- **Law**: the first-listed diagnosis is not an external-cause code (first letter V, W, X or Y); no code appears twice
  on one claim.
- **Why**: external-cause codes describe "the circumstance causing an injury, not the nature of the injury" [S27]; "Each
  unique ICD-10-CM diagnosis code may be reported only once for an encounter" [S13, S28].
- **Yes**: `[S52501A, W010XXA]`.
- **No**: `[W010XXA, S52501A]` rejected; `[E119, I10, E119]` rejected; both with `COD-4`.
- **Test**: `py: acceptance/test_coding.py::test_cod4_principal_and_duplicates`.
- **Owner**: Python, coding.

### COD-5 Age edits use completed years on the date of service
- **Law**: age is the number of birthdays reached on or before the DOS (a 29 February birthday counts on 1 March in a
  common year; plan rule). Ranges are inclusive: newborn 0; pediatric 0 to 17; maternity 9 to 64; adult 15 to 124. A
  code in an age list with an age outside the range is rejected. The sex-conflict edit ships switched off.
- **Why**: Medicare Code Editor v43.1 ranges [S22, S23]; sex conflict "deactivated as of 10/01/2024" [S24]. The four
  lists in `data/mce/age_edits.tsv` are extracted from the same federal file.
- **Yes**: `Z00129` (pediatric list), born 2008-11-20, DOS 2026-11-19: age 17, accepted. `F0390` (adult list), age 15, accepted.
- **No**: `Z00129`, born 2008-11-20, DOS 2026-11-20: age 18, rejected with `COD-5`. `Z3800` (newborn list), age 1, rejected.
- **Test**: `py: acceptance/test_coding.py::test_cod5_age_boundaries_and_leap_day`.
- **Owner**: Python, coding.

---

## EDT. Edits (Java). All pairs and limits are fictional tables shaped like the CMS files.

Scope and order: every edit looks at the lines of one claim and nothing else (G-5); "same member, same DOS" means lines
of that claim with the same DOS. A line gets one result. EDT-1 and EDT-2 are judged before EDT-3; unit sums count every
line, denied or not.

### EDT-1 In an active pair, column two is denied and column one is paid
- **Law**: when both codes of a pair are billed for the same member on the same DOS, and
  `effective_date <= DOS` and (`deletion_date` is empty or `DOS <= deletion_date`), the column-two line is denied and the
  column-one line passes. The column-one line counts as billed even when another edit denies it. The denial is labelled
  `EDT-1` with reason `PLAN-110` when neither line of the pair carries a bypass modifier (EDT-2 labels the other case).
- **Why**: "the Column One code is eligible for payment" [S29]; the file layout carries effective and deletion dates
  (`FINDINGS.md` §1 cites [S38] for the column list; that span quotes only the file's copyright line, so the columns rest
  on the researchers' reading of the file head and are re-read by the data cell before the table is built).
- **Yes**: pair (`ZZ120`, `ZZ121`, effective 2025-10-01): `ZZ121` denied, `ZZ120` passes.
- **No**: denying `ZZ120`; or denying `ZZ131` on DOS 2026-07-01 under pair (`ZZ130`, `ZZ131`) deleted 2026-06-30.
- **Test**: `java: Edt1PtpTest.columnTwoDeniedOnlyWhileActive`.
- **Owner**: Java, edits.

### EDT-2 A modifier bypasses a pair only when the pair allows it
- **Law**: a column-two denial is lifted only if the pair's modifier indicator is 1 and either line of the pair carries
  a modifier from `bypass_modifiers.csv` (`XE`, `XP`, `XS`, `XU`). Indicator 0 is never bypassed. Indicator 9 grants
  nothing. A column-two line paired with several column-one lines is judged pair by pair: its denial stands if
  any one of those pairs is not lifted (verifier note, wave 2; no row of `ptp_pairs.csv` exercises it yet). When either line carries a bypass modifier and the denial stands, it is labelled `EDT-2` with reason
  `PLAN-111`; with no bypass modifier on either line it is `EDT-1` with `PLAN-110`. A modifier outside the list (`RT`)
  is not a bypass modifier.
- **Why**: indicator values 0, 1, 9 are defined in the file header (`FINDINGS.md` §1, same caveat as EDT-1); OIG: 40 percent of pairs billed with the bypass
  modifier "did not meet program requirements" [S68]; since July 2019 the modifier may sit on either code [S70].
- **Yes**: pair (`ZZ140`, `ZZ141`, indicator 1), `ZZ141` billed with `XS`: both lines pass.
- **No**: pair (`ZZ120`, `ZZ121`, indicator 0), `ZZ121` billed with `XS`: still denied with `EDT-2`, `PLAN-111`. Pair
  (`ZZ150`, `ZZ151`, indicator 9) on 2025-10-01, `ZZ151` billed with `XU`: denied with `EDT-2`.
- **Test**: `java: Edt2ModifierTest.bypassRequiresIndicatorOne`.
- **Owner**: Java, edits.

### EDT-3 A unit limit of zero is a limit, and date-of-service limits sum across lines
- **Law**: `limitFor(code, dos)` returns "no limit" only when the code has no row. A limit of 0 denies every unit. When
  the row's adjudication indicator is 2 or 3, units are summed over all lines for the same member, code and DOS, and if
  the sum exceeds the limit all those lines are denied; when it is 1 each line is judged alone (plan rule). `unit_limits.csv` has no date column, so
  `dos` cannot change the limit today; a dated table would need this law amended first (verifier note, wave 2).
- **Why**: an MUE is the maximum units "on the vast majority of appropriately reported claims" [S32]; OIG: "6 units ...
  incorrectly billed 60" [S67], and 66 percent of the overpayments "could have been prevented" [S66].
- **Yes**: `ZZ310` (limit 6, indicator 3): lines of 2 and 4 units pass. A code with no row: any units pass.
- **No**: `ZZ310` on three lines of 4, 4 and 4 units: all three denied with `EDT-3`. `ZZ900` (limit 0), 1 unit: denied.
- **Test**: `java: Edt3MueTest.zeroIsALimitAndDateOfServiceLimitsSum`.
- **Owner**: Java, edits.

---

## ADJ. Adjudication (Java)

Order within a line: a line that edits denied stays denied (S-3). Otherwise ADJ-1, ADJ-2 and ADJ-4 are checked in that
order and the first refusal denies the line. A denied line has `allowed_cents` 0, `paid_cents` 0, a `denial` with the law
and reason, and exactly one `PLAN` adjustment equal to `billed_cents` with the same law and reason. ADJ-3 applies only to
a line that is still payable. Adjudication looks at one claim at a time (G-5).

### ADJ-1 Timely filing is one calendar year, inclusive
- **Law**: a line is timely when `received_date <= DOS plus one calendar year` (29 February plus one year is 28 February).
  A late line is denied with reason `PLAN-129`.
- **Why**: the plan copies the Medicare form of words, "no later than the close of the period ending 1 calendar year after
  the date of service" [S65].
- **Yes**: DOS 2025-11-03, received 2026-11-03: timely. DOS 2027-03-10, received 2028-03-10 (366 days, across 29 February): timely.
- **No**: DOS 2025-11-03, received 2026-11-04: denied with `ADJ-1`, `PLAN-129`.
- **Test**: `java: Adj1TimelyFilingTest.anniversaryDayIsTimelyNextDayIsLate`.
- **Owner**: Java, adjudication.

### ADJ-2 The price comes from an explicit place-of-service table
- **Law**: `allowed_cents = min(billed_cents, fee(code, rate_class, DOS) * units)`, where `rate_class` is read from
  `pos_rate_class.csv`. A place of service missing from that table denies the line; there is no default class.
  The fee is the `fee_schedule.csv` row for the code and rate class with the latest `effective_date` on or before the
  DOS; no such row denies the line the same way (`PLAN-130`). When `billed_cents` is above the allowed amount, the
  difference is a `PLAN` adjustment with reason `PLAN-145` and law `ADJ-2`.
- **Why**: place-of-service codes are two-digit setting codes maintained by CMS [S45, S46]; an `else` branch silently
  prices every new setting at one class (author-derived bug class).
- **Yes**: `ZZ120`, POS `11`: non-facility fee 18500. POS `22`: facility fee 11200.
- **No**: POS `10` priced as facility because it "is not 11"; POS `98` (not in the table) priced at all.
- **Test**: `java: Adj2PricingTest.rateClassComesFromTheTable`.
- **Owner**: Java, adjudication.

### ADJ-3 Member share comes only from member-group adjustments
- **Law**: for a payable line, in order: deductible remaining is taken from the allowed amount, then coinsurance
  `Money.pct(rest, coinsurance_bps)`; the plan pays what is left. `billed - allowed` is a `PLAN` group adjustment
  (written under ADJ-2). Member responsibility is the sum of `MEMB` group adjustments and nothing else.
  The benefit row is (`plan_id` of the member, network of the claim's rendering NPI in `providers.jsonl`; an NPI with no
  row is `out`). Deductible remaining starts at `max(0, deductible_cents - deductible_met_cents)`: the member has one
  met amount, compared with the deductible of whichever row applies. It is used up line by line within the claim, in
  line order, and never carries from one claim to another (plan rule; `members.jsonl` is read-only). The deductible
  taken is `MEMB-201`, the coinsurance `MEMB-202`, both with law `ADJ-3`.
- **Why**: a contractual write-off shown as a member balance bills people for money they do not owe (author-derived
  bug class; reason-code shape after the public CARC list, which we do not ship [S47, S84]).
- **Yes**: billed 20000, allowed 18500, deductible met, 2000 bps: `PLAN-145` 1500 (law `ADJ-2`), `MEMB-202` 3700
  (law `ADJ-3`), paid 14800. Billed 18500, allowed 18500: no `PLAN-145` entry at all.
- **No**: member responsibility reported as `billed - paid` = 5200.
- **Test**: `java: Adj3BenefitsTest.memberShareIsMembGroupOnly`.
- **Owner**: Java, adjudication.

### ADJ-4 Coverage is decided on the date of service
- **Law**: a line is payable only if `coverage_start <= DOS <= coverage_end` and (`date_of_death` is empty or
  `DOS <= date_of_death`), read from `members.jsonl`. Otherwise it is denied with `PLAN-131`. An empty `coverage_end`
  never ends. A member with no row is not covered.
- **Why**: OIG: $23 million paid in 2011 after beneficiaries' deaths, 11 percent from "missing or incorrect dates of
  death" [S75, S76].
- **Yes**: member `ZZM000000016`, coverage 2025-01-01 to 2026-05-31, DOS 2026-05-31: payable. Member `ZZM000000013`,
  date of death 2026-03-15, DOS 2026-03-15: payable.
- **No**: member `ZZM000000013`, date of death 2026-03-15, DOS 2026-03-16: denied with `ADJ-4`. Member `ZZM000000016`,
  DOS 2026-06-01: denied with `ADJ-4`.
- **Test**: `java: Adj4EligibilityTest.coverageAndDeathAreJudgedOnDateOfService`.
- **Owner**: Java, adjudication.

---

## AUD. Audit (Python)

### AUD-1 A flag is computed from contract fields, and its clean twin stays clean
- **Law**: each audit rule reads only contract fields of the adjudicated records, plus two plan tables,
  `ptp_pairs.csv` and `bypass_modifiers.csv`. Every rule has a twin: a provider whose claims differ only in the field the
  rule reads; the rule fires on the seeded one and not on the twin. The provider is the claim's `rendering_npi`.
  The two shipped rules:
  - `bypass-saturation` (law `EDT-2`). A column-two line is a line whose procedure is in the `column2` column of
    `ptp_pairs.csv`, whatever the pair's dates and whether or not its partner was billed. For one provider, N is the
    number of claims with a column-two line and B the number of those where a column-two line carries a bypass
    modifier. The rule fires when `B >= 5` and `100 * B >= 80 * N`. Evidence: the B claims.
  - `units-ceiling` (law `EDT-3`). Fires for a provider and a procedure code when 3 or more claims each have a line of
    that code denied under `EDT-3`. Evidence: those claims. Three denied lines on one claim count once.
- **Why**: OIG's modifier findings [S68, S69]; a rule that reads a label field measures the label, not the behaviour
  (seed audit §2 found exactly that).
- **Yes**: provider `1900000028` (6 of 6 column-two lines with `XS`): flagged.
- **No**: twin provider `1900000036` (same claims, 1 of 6 with `XS`): not flagged; a provider with 4 of 4 is not flagged
  (under 5 claims); a provider with two `EDT-3` claims for `ZZ310` is not flagged (the units-ceiling twin, which lives in
  the acceptance test, not in the fixtures); and no rule may read `data/fixtures/labels.jsonl`.
- **Test**: `py: acceptance/test_audit.py::test_aud1_seeded_fires_twin_does_not`.
- **Owner**: Python, audit.

### AUD-2 A finding can be traced
- **Law**: every finding names its rule, the law it relies on, and the claim IDs that are its evidence, sorted. Audit
  changes no amount. A finding is written, identically, on every claim in its evidence and on no other claim, so the
  result does not depend on input order. A count of findings counts distinct findings.
- **Why**: G-6 and CON-3 applied to audit; a finding without evidence cannot be reviewed.
- **Yes**: `{"rule": "units-ceiling", "law": "EDT-3", "evidence": ["CLM-2026-000188", "CLM-2026-000190", "CLM-2026-000197"]}`.
- **No**: `{"rule": "units-ceiling", "score": 0.91}`.
- **Test**: `py: acceptance/test_audit.py::test_aud2_findings_carry_law_and_sorted_evidence`.
- **Owner**: Python, audit.

---

## APL. Appeals (Python; built by learners from `docs/appeals/APPEALS-SPEC.md`)

### APL-1 The appeal window is 180 calendar days, inclusive
- **Law**: an appeal filed more than 180 days after the decision date is `dismissed` with `PLAN-301`. (Plan rule.)
- **Why**: fictional plan rule, fixed so the boundary is testable.
- **Yes**: decision 2026-11-10, filed 2027-05-09 (day 180): considered.
- **No**: filed 2027-05-10 (day 181): dismissed with `APL-1`.
- **Test**: `py: acceptance/test_appeals.py::test_apl1_window_boundary`.
- **Owner**: Python, appeals.

### APL-2 An appeal is decided against the law that caused the denial
- **Law**: the outcome is one of `upheld`, `overturned`, `dismissed`. A line can be overturned only if it was denied,
  its denial law is marked `yes` in `appealable_laws.csv`, and the appeal supplies the evidence that table names for
  that law. If the evidence field is missing the denial is upheld, with the denial's law and reason. Appeals of paid
  lines and of laws marked `no` (or with no row) are dismissed with law `APL-2` and reason `PLAN-302`, net 0.
- **Why**: G-6: a decision traceable to a law can be re-examined against that law and no other.
- **Yes**: line denied under `ADJ-1`; evidence `proof_of_receipt_date: 2026-11-03` with DOS 2025-11-03: overturned.
- **No**: line denied under `EDT-2` (indicator 0) with evidence "modifier was correct": dismissed with `APL-2`,
  `PLAN-302`; `EDT-2` is not appealable. Line denied under `ADJ-1` with only a note and no `proof_of_receipt_date`: upheld.
- **Test**: `py: acceptance/test_appeals.py::test_apl2_decision_table`.
- **Owner**: Python, appeals.

### APL-3 Overturning pays the difference once
- **Law**: an overturned line produces one reversal of the original adjustment and one new adjudicated line taken from
  the Java adjudicator's output for the corrected claim; the net change equals the new `paid_cents`. Deciding the same
  appeal ID again returns the same decision and adds no money.
- **Why**: reprocessing after a correction must adjust, not pay again [S40]; G-5.
- **Yes**: original paid 0, corrected paid 14800: net +14800; the same appeal submitted twice: still +14800.
- **No**: two decisions for one appeal ID totalling +29600.
- **Test**: `py: acceptance/test_appeals.py::test_apl3_overturn_is_idempotent_and_balanced`.
- **Owner**: Python, appeals.

---

## S. Seam laws (which local laws compose across two parts)

| ID | Seam | Composes | Law | Test |
|---|---|---|---|---|
| S-1 | intake to coding (Python to Python) | CON-2, INT-3, COD-1 | Intake copies diagnosis text into `raw` untouched; only coding writes `code`. Yes: intake passes `s72.001a`; coding writes `S72001A`. No: intake "cleans" it to `S72001`. | `py: acceptance/test_seams.py::test_s1_intake_preserves_raw_diagnosis` |
| S-2 | coding to edits (Python to Java) | CON-1, CON-3, COD-3, G-1 | Edits reads only claims whose `coding.status` is `accepted`, and uses the line DOS, not `coding.release_id`, for its own tables. Yes: a claim coded under FY2026 with DOS 2026-07-01 is edited with pairs active on 2026-07-01. No: Java re-validates or rewrites a diagnosis. | `java: S2CodingToEditsTest.readsPythonOutputUnchanged` (input is the committed Python golden output) |
| S-3 | edits to adjudication (Java to Java) | EDT-1..3, ADJ-3, G-6 | A line denied by edits has `paid_cents` 0 and exactly one `PLAN` adjustment equal to `billed_cents` that carries the edit's law ID. Yes: `ZZ121` denied under `EDT-1`: `PLAN-110`, 9000, law `EDT-1`. No: the line is priced and paid, or denied with law `ADJ-2`. | `java: S3EditsToAdjudicationTest.editDenialsCarryThroughWithLaw` |
| S-4 | adjudication to audit and appeals (Java to Python) | CON-1, CON-3, AUD-2, APL-2 | Python reads Java's adjudicated records without loss, and every denial it sees has a law that is either in `appealable_laws.csv` or explicitly marked not appealable. Yes: every law ID that can deny a line (`EDT-1..3`, `ADJ-1`, `ADJ-2`, `ADJ-4`) has a row. No: a new denial law added in Java with no row. | `py: acceptance/test_seams.py::test_s4_every_denial_law_is_classified` |

## P. Whole-pipeline laws

| ID | Composes | Law | Test |
|---|---|---|---|
| P-1 | G-6 over all stages | Conservation: for the fixture batch, claims in = claims audited + all rejects, stage by stage, and the counts equal `data/expected/counts.json`. | `py: acceptance/test_pipeline.py::test_p1_conservation` |
| P-2 | G-2, ADJ-3, S-3 | Money: over the batch, sum of billed = sum of paid + sum of all adjustments, and the member and plan totals equal `data/expected/control-totals.json`. | `py: acceptance/test_pipeline.py::test_p2_control_totals` |
| P-3 | G-1, G-5, COD-3 | Replay: the pipeline run with the input sorted by claim ID, in reverse claim-ID order, sorted by (earliest line DOS, claim ID), and with the Python stages on a forced date of 2031-01-01 (the Java stages read no clock: G-1's source scan) gives the same set of records, and each equals `data/expected/pipeline.jsonl`. | `py: acceptance/test_pipeline.py::test_p3_replay_matches_golden` |

## Deliberately left out (so the ontology stays small)

Excludes1 and Excludes2 notes, "code first" sequencing, manifestation lists, laterality inference from text, ICD-10-PCS,
overlapping stays, frequency edits, facility and DME unit tables, replacement edit files, re-adjudication reversals
outside appeals, free-text-to-code search. Each is real and cited in `FINDINGS.md`; each is a candidate for a later
law only if a lab needs it.
