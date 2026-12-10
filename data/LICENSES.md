# Licences and provenance of the vendored reference data

Everything under `data/icd10cm/`, `data/hcpcs/`, `data/mce/` and `data/pos/` is derived from six files that the US
Centers for Medicare & Medicaid Services (CMS) publishes. The exact URLs, the retrieval date and the sha256 of each download are pinned in
`SOURCES.json`; the sha256 of each generated table is pinned there too.

| Source name | URL (CMS) | Generated file |
|---|---|---|
| `icd10cm-fy2026` | https://www.cms.gov/files/zip/2026-code-descriptions-tabular-order.zip | `icd10cm/fy2026.tsv` |
| `icd10cm-fy2027` | https://www.cms.gov/files/zip/2027-code-descriptions-tabular-order.zip | `icd10cm/fy2027.tsv` |
| both ICD files | (derived) | `icd10cm/fy2026-to-fy2027.tsv` |
| `hcpcs-2027-jan` | https://www.cms.gov/files/zip/january-2027-alpha-numeric-hcpcs-file.zip | `hcpcs/hcpcs2027-jan.tsv` |
| `icd10cm-2026-april` (check only, not vendored) | https://www.cms.gov/files/zip/april-1-2026-code-descriptions-tabular-order.zip | none; its billable set is compared with `fy2026.tsv` and recorded as `billable_count` and `billable_sha256` in `SOURCES.json` |
| `mce-v43-1` | https://www.cms.gov/files/zip/definition-medicare-code-edits-v43-1.zip | `mce/age_edits.tsv` (the four age-conflict code lists only; no descriptions) |
| `pos-code-sets` | https://www.cms.gov/medicare/coding-billing/place-of-service-codes/code-sets | `pos/pos.tsv` (assigned two-digit codes and names; unassigned ranges left out) |
| (hand-written data) | DATA.md section 2.3, row 1 | `icd10cm/releases.json` (the two release rows; a release is data) |

## Public-domain status

**Basis.** These are works of the United States Government. Title 17, section 105 says (Cornell LII copy captured
2026-12-09, https://www.law.cornell.edu/uscode/text/17/105):

> Copyright protection under this title is not available for any work of the United States Government

CMS publishes no separate licence file with the ICD-10-CM zips (none found inside the zips we opened). Public-domain
status therefore rests on section 105, not on a CMS licence grant. Confidence: high for ICD-10-CM (a federal product
maintained by CDC/NCHS and CMS); medium-high for HCPCS Level II (see "What we excluded" for the one third-party
carve-out in the file).

**ICD-10-CM.** CDC states that FY2027 is the current release (https://www.cdc.gov/nchs/icd/icd-10-cm/files.html):

> This release replaces the FY26, April 1, 2026, release

The order file's own documentation defines the flag we normalise into the `billable` column (from `icd10OrderFiles.pdf`
inside the downloaded zip):

> 1 if the code is valid for submission for HIPAA-covered transactions.

> 0 if the code is a “header” –not valid for HIPAA-covered transactions.

**HCPCS Level II.** CMS describes the file as a public use file
(https://www.cms.gov/medicare/coding-billing/healthcare-common-procedure-system/quarterly-update):

> The official update of the HCPCS code system is available as a public use file below.

**Medicare Code Editor and place of service.** Both are CMS publications, so section 105 applies in the same way. The
code-editor definitions text carries an AHA notice for UB-04 information; we take only ICD-10-CM code strings (no
descriptions, no UB-04 content) from its age-conflict lists. The place-of-service page is a CMS code set page; we keep
the code and CMS's name for it, not the long description. Retrieved 2026-12-09; sha256 in `SOURCES.json`.

## What we excluded, and why

* **CPT (AMA).** The HCPCS contractor file's record layout (`HCPC2027_recordlayout.txt`, in the zip) warns:

  > Any other use violates the AMA copyright.

  The alpha-numeric file we use has no numeric (Level I, CPT) codes, and the builder stops with an error if one
  ever appears. Only procedure records whose code is one letter plus four digits are kept. No CPT code number, no
  CPT descriptor and no AMA-derived table (NCCI PTP, MUE rows for CPT) is vendored. Modifier records are dropped.
* **CDT (ADA).** The same record layout says Level II "Includes codes and descriptors copyrighted by the American
  Dental Association's current dental terminology". The builder skips every D-series code (none appear in this
  file; the skip is a guard for later releases).
* **Not vendored at all:** NCCI PTP and MUE files, CARC/RARC lists, ICD-10-PCS. See
  `research/claims-domain-2026-12/FINDINGS.md` in the courseware repository for the reasons.

## Size cut (budget: about 12 MB)

The full order files would be about 13.2 MB for the two ICD years alone. To fit the budget the ICD tables keep:

* every row with `billable = 1` (74,719 in FY2026, 74,879 in FY2027), and
* the header rows (`billable = 0`) of length 3, 4 and 6: categories, subcategories, and the six-character
  parents of seven-character codes (for example `S72.001`, `T36.0X1`), which is where the "7th character is
  required" and "placeholder X" rules bite.

Dropped: all five-character header rows (7,435 in FY2026, 7,452 in FY2027). They carry only a description, and
every one is derivable as a proper prefix of a kept billable code, so no rule loses information. Result: 90,751
rows in `fy2026.tsv`, 90,951 in `fy2027.tsv`; `data/` totals about 12.8 MB, slightly above the "about 12 MB" target
(the test budget is 13 MB). Going lower would mean dropping the six-character headers the lab examples use.

## Notes on the change table

`fy2026-to-fy2027.tsv` compares billable codes: 190 added, 30 deleted, 4 revised, matching FINDINGS.md (+190/-30). A
"deleted" row means the code is no longer billable in FY2027. In 15 of the 30 cases the code still exists in FY2027 as
a header because CMS expanded it (for example `D691` became `D6911` and `D6919`); the other 15 are gone entirely.

## Fictional data: `data/plan/` and `data/fixtures/`

`data/plan/` (members, providers, fee schedule, benefits, scenarios and the other invented tables) and `data/fixtures/`
(claims, labels and appeals) are fictional and generated by `tools/gen-plan.ts` and `tools/gen-fixtures.ts`. They contain no PHI and no real
organizations, and they carry no third-party licence: they are written for this courseware (DATA.md section 6, item 5).
