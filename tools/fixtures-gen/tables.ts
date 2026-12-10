// The vendored reference tables the generator draws from (data/plan, data/icd10cm, data/mce). Read-only.
import { readFileSync } from "node:fs";
import { join } from "node:path";

export const FY2027_START = "2026-10-01";
export const AUDIT = ["1900000028", "1900000036"] as const;

export interface Member {
  id: string; dob: string; sex: "F" | "M"; plan: string; start: string; end: string | null; death: string | null; met: number;
}
// One row of data/plan/scenarios.csv (DATA.md section 9): a procedure, the diagnoses it goes with, who and where.
export interface ScenarioRow { id: string; code: string; dx: string[]; min: number; max: number; sex: "F" | "M" | "any"; pos: string[] }
export interface Provider { npi: string; network: string }
export interface Ptp { c1: string; c2: string; eff: string; del: string; ind: string }
export interface Fee { code: string; cls: string; eff: string; cents: number }
export interface Tables {
  fees: Fee[]; ptp: Ptp[]; limits: Map<string, { limit: number; ind: string }>; posClass: Map<string, string>;
  members: Member[]; providers: Provider[]; bypass: Set<string>; col2: Set<string>;
  billable: [Set<string>, Set<string>]; ageEdits: Map<string, string>; feeCodes: string[]; scenarios: ScenarioRow[];
  deductibles: Map<string, number>; // benefits.csv: "plan|network" to deductible_cents
}

const lines = (path: string): string[] => readFileSync(path, "utf8").split("\n").filter((l) => l !== "" && !l.startsWith("#"));

function csv(root: string, name: string): Record<string, string>[] {
  const [head, ...rows] = lines(join(root, "data", "plan", name)).map((l) => l.split(","));
  return rows.map((r) => Object.fromEntries(head!.map((h, i) => [h, r[i] ?? ""])));
}

function jsonl(root: string, name: string): Record<string, string | number | null>[] {
  return lines(join(root, "data", "plan", name)).map((l) => JSON.parse(l) as Record<string, string | number | null>);
}

function billableSet(root: string, file: string): Set<string> {
  const rows = lines(join(root, "data", "icd10cm", file)).slice(1).map((l) => l.split("\t"));
  return new Set(rows.filter((r) => r[2] === "1").map((r) => r[0]!));
}

export function loadTables(root: string): Tables {
  const ptp = csv(root, "ptp_pairs.csv").map((r) => ({ c1: r.column1!, c2: r.column2!, eff: r.effective_date!, del: r.deletion_date!, ind: r.modifier_indicator! }));
  const fees = csv(root, "fee_schedule.csv").map((r) => ({ code: r.code!, cls: r.rate_class!, eff: r.effective_date!, cents: Number(r.fee_cents) }));
  const ageRows = lines(join(root, "data", "mce", "age_edits.tsv")).slice(1).map((l) => l.split("\t"));
  return {
    fees, ptp,
    limits: new Map(csv(root, "unit_limits.csv").map((r) => [r.code!, { limit: Number(r.limit), ind: r.adjudication_indicator! }])),
    posClass: new Map(csv(root, "pos_rate_class.csv").map((r) => [r.pos!, r.rate_class!])),
    members: jsonl(root, "members.jsonl").map((m) => ({
      id: String(m.member_id), dob: String(m.dob), sex: m.sex === "F" ? "F" as const : "M" as const, plan: String(m.plan_id), start: String(m.coverage_start),
      end: m.coverage_end === null ? null : String(m.coverage_end), death: m.date_of_death === null ? null : String(m.date_of_death),
      met: Number(m.deductible_met_cents),
    })),
    providers: jsonl(root, "providers.jsonl").map((p) => ({ npi: String(p.npi), network: String(p.network) })),
    bypass: new Set(csv(root, "bypass_modifiers.csv").map((r) => r.modifier!)),
    col2: new Set(ptp.map((p) => p.c2)),
    billable: [billableSet(root, "fy2026.tsv"), billableSet(root, "fy2027.tsv")],
    ageEdits: new Map(ageRows.map((r) => [r[1]!, r[0]!])),
    feeCodes: [...new Set(fees.map((f) => f.code))],
    deductibles: new Map(csv(root, "benefits.csv").map((r) => [`${r.plan_id}|${r.network}`, Number(r.deductible_cents)])),
    scenarios: csv(root, "scenarios.csv").map((r) => ({
      id: r.scenario_id!, code: r.procedure_code!, dx: r.dx_codes!.split("|"), min: Number(r.min_age), max: Number(r.max_age),
      sex: r.sex as ScenarioRow["sex"], pos: r.pos_codes!.split("|"),
    })),
  };
}

export const releaseIndex = (dos: string): 0 | 1 => (dos >= FY2027_START ? 1 : 0);
export const billableOn = (t: Tables, code: string, dos: string): boolean => t.billable[releaseIndex(dos)].has(code);

// DATA.md 7.7: the row for the code, the line's rate class, and the latest effective date on or before the DOS.
export function feeFor(t: Tables, code: string, pos: string, dos: string): number | undefined {
  const cls = t.posClass.get(pos);
  const rows = t.fees.filter((f) => f.code === code && f.cls === cls && f.eff <= dos).sort((a, b) => (a.eff < b.eff ? 1 : -1));
  return rows[0]?.cents;
}

export const covered = (m: Member, dos: string): boolean =>
  m.start <= dos && (m.end === null || dos <= m.end) && (m.death === null || dos <= m.death);

export const networkOf = (t: Tables, npi: string): string | undefined => t.providers.find((p) => p.npi === npi)?.network;

// True when adding code to a claim that already has `have` would put both codes of one PTP pair on it.
export const pairsWith = (t: Tables, code: string, have: readonly string[]): boolean =>
  t.ptp.some((p) => (p.c1 === code && have.includes(p.c2)) || (p.c2 === code && have.includes(p.c1)));

// W3-F-1: a member has met the deductible when nothing is left on any row the member's claims can use. QF-STANDARD members
// stay in network (DATA.md 7.8), so only the in-network row counts for them; QF-PLUS members may go out, so both rows count.
// A member who has not is held back for the few claims built for them (deductibleClaims), and has one or two claims in all.
export const settled = (t: Tables, m: Member): boolean =>
  m.met >= (t.deductibles.get(`${m.plan}|in`) ?? 0) && (m.plan === "QF-STANDARD" || m.met >= (t.deductibles.get(`${m.plan}|out`) ?? 0));
