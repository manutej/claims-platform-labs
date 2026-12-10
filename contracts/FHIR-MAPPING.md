# Intake input: FHIR-shaped, not FHIR-conformant

Intake reads a small subset of the HL7 FHIR R4 `Claim` resource (CC0). The repository says "FHIR-shaped", never
"FHIR-conformant". Every input field intake reads is listed here; any other field in an input is ignored by intake and
never copied. All identifiers and values in the repository are fictional.

| # | FHIR path (input) | Internal field (`claim.schema.json`) | Rule |
|---:|---|---|---|
| 1 | `resourceType` | none | must be `Claim`, else intake rejects the input |
| 2 | `id` | `claim_id` | copied; shape `CLM-YYYY-NNNNNN` |
| 3 | `created` | `received_date` | date part only, `YYYY-MM-DD` (CON-2) |
| 4 | `contained[Patient].identifier[0].value` | `member.member_id` | shape `ZZM` plus nine digits |
| 5 | `contained[Patient].birthDate` | `member.dob` | `YYYY-MM-DD` (CON-2) |
| 6 | `provider.identifier.value` | `billing_npi` | NPI check digit enforced by INT-1 |
| 7 | `careTeam[0].provider.identifier.value` | `rendering_npi` | NPI check digit enforced by INT-1 |
| 8 | `diagnosis[].sequence` | `diagnoses[].seq` | integer, 1 or more |
| 9 | `diagnosis[].diagnosisCodeableConcept.coding[0].code` | `diagnoses[].raw` | copied untouched, never rewritten (CON-2, S-1) |
| 10 | `item[].sequence` | `lines[].line` | integer, 1 or more |
| 11 | `item[].servicedDate` | `lines[].dos` | `YYYY-MM-DD` (CON-2) |
| 12 | `item[].productOrService.coding[0].code` | `lines[].procedure` | upper-case, no dot (CON-2); shape checked by INT-3 |
| 13 | `item[].modifier[].coding[0].code` | `lines[].modifiers` | sorted array of two-character strings (CON-2) |
| 14 | `item[].quantity.value` | `lines[].units` | integer, 1 or more |
| 15 | `item[].net.value` | `lines[].billed_cents` | decimal text to integer cents (G-2, INT-3) |
| 16 | `item[].locationCodeableConcept.coding[0].code` | `lines[].pos` | two digits |

Internal fields with no FHIR source in the list above:

- `schema_version`: written by intake (`1.0`, CON-3).
- `lines[].dx`: the pointers from a line to `diagnoses[].seq`. The architecture's list of input fields has no path for
  them. FHIR carries them as `item[].diagnosisSequence`; that path is not in the list of 16, so this mapping does
  not claim intake reads it. Ruled (`spec/WAVE2-RULINGS.md` R-37): intake writes every diagnosis `seq` of the
  claim, ascending, on every line; nothing downstream reads it.

Sections written by later stages (`coding`, `edits`, `adjudication`, `audit`) have no FHIR source.
