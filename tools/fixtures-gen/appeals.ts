// The 12 appeals (DATA.md section 4): every row of the APL-2 decision table, both sides of the APL-1 boundary (day 180
// and day 181), and one appeal ID repeated byte for byte (APL-3). Each names a denied line by the claim's tag.
import { addDays, addOneYear } from "./dates";
import { appealId } from "../ids";
import type { Claim } from "./model";

type Evidence = Record<string, string | number>;
const DECIDED = "2026-11-10"; // the usual decision date; a claim received later is decided the day after it arrived
const AS_OF = "2026-12-09";

interface Spec { tag: string; line: number; filed: number; evidence: (c: Claim) => Evidence; }

const note = (text: string) => (): Evidence => ({ note: text });
const SPECS: Spec[] = [
  { tag: "adj1-late", line: 1, filed: 14, evidence: (c) => ({ proof_of_receipt_date: addDays(addOneYear(c.dos), -5) }) }, // overturned
  { tag: "adj4-end", line: 1, filed: 20, evidence: (c) => ({ coverage_correction: addDays(c.dos, 45) }) }, // overturned
  { tag: "edt3-zz310-a", line: 1, filed: 25, evidence: () => ({ units_correction: 6 }) }, // overturned
  { tag: "adj2-pos98", line: 1, filed: 30, evidence: () => ({ pos_correction: "11" }) }, // overturned
  { tag: "adj4-death", line: 1, filed: 12, evidence: note("member was covered") }, // appealable law, no evidence: upheld
  { tag: "edt3-zz900", line: 1, filed: 16, evidence: note("limit should be higher") }, // appealable law, no evidence: upheld
  { tag: "edt2-xs", line: 2, filed: 21, evidence: note("modifier was correct") }, // indicator 0: not appealable
  { tag: "edt1-ZZ140", line: 2, filed: 22, evidence: note("separate service") }, // EDT-1: not appealable
  { tag: "r10", line: 1, filed: 8, evidence: note("please recheck") }, // a paid line: dismissed
  { tag: "adj1-400", line: 1, filed: 180, evidence: () => ({ proof_of_receipt_date: "2026-11-03" }) }, // day 180: considered
  { tag: "edt3-zz310-c", line: 1, filed: 181, evidence: () => ({ units_correction: 2 }) }, // day 181: dismissed (APL-1); 4 units become 2, so 2+4+4 is still over 6
];

// APL-1 counts from the decision date, so a decision never predates the claim it decides (data review R1, F-7).
const decidedOn = (c: Claim): string => {
  const day = addDays(c.created, 1);
  return day > AS_OF ? AS_OF : day > DECIDED ? day : DECIDED;
};

export function buildAppeals(byTag: Map<string, { id: string; claim: Claim }>): object[] {
  const rows = SPECS.map((s, i) => {
    const hit = byTag.get(s.tag);
    if (hit === undefined) throw new Error(`appeals: no claim tagged ${s.tag}`);
    return {
      schema_version: "1.0", appeal_id: appealId(2027, i + 1), claim_id: hit.id, line: s.line, decision_date: decidedOn(hit.claim),
      filed_date: addDays(decidedOn(hit.claim), s.filed), evidence: s.evidence(hit.claim),
    };
  });
  return [...rows, rows[0]!]; // APL-3: the same appeal submitted twice
}
