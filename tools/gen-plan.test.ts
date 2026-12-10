// Tests for tools/gen-plan.ts (cell 1.3): the 11 fictional plan tables of DATA.md section 3.
// Oracle: the row counts and "must include" rules written in DATA.md section 3, not the generator's output.

import { describe, expect, test } from "bun:test";
import { readFileSync } from "node:fs";
import { join, resolve } from "node:path";
import { buildPlan, buildScenarios } from "./gen-plan";
import { fictionalNpi } from "./ids";

const PLAN_DIR = join(resolve(import.meta.dir, ".."), "data", "plan");
const BANNER = "# FICTIONAL. Quillfeather Health Plan is not a real plan. Not CMS, NCCI, MUE or X12 data.";

const plan = buildPlan();

function table(name: string): Record<string, string>[] {
  const lines = plan[name]!.split("\n").filter((l) => l !== "" && !l.startsWith("#"));
  const header = lines[0]!.split(",");
  return lines.slice(1).map((l) => Object.fromEntries(l.split(",").map((v, i) => [header[i]!, v])));
}
function jsonl(name: string): Record<string, unknown>[] {
  return plan[name]!.split("\n").filter((l) => l !== "").map((l) => JSON.parse(l));
}

describe("the 11 tables", () => {
  test("exactly the eleven files of DATA.md section 3", () => {
    expect(Object.keys(plan).sort()).toEqual([
      "appealable_laws.csv", "benefits.csv", "bypass_modifiers.csv", "fee_schedule.csv", "members.jsonl",
      "pos_rate_class.csv", "procedures_fictional.csv", "providers.jsonl", "ptp_pairs.csv", "reason_codes.csv",
      "unit_limits.csv",
    ]);
  });
  test("every csv starts with the banner, then a header row", () => {
    for (const [name, text] of Object.entries(plan)) {
      if (name.endsWith(".csv")) expect(text.split("\n")[0]).toBe(BANNER);
      expect(text.endsWith("\n")).toBe(true);
    }
  });
  test("row counts", () => {
    const counts: Record<string, number> = {
      "procedures_fictional.csv": 40, "ptp_pairs.csv": 30, "bypass_modifiers.csv": 4, "unit_limits.csv": 20,
      "pos_rate_class.csv": 8, "benefits.csv": 4, "reason_codes.csv": 16, "appealable_laws.csv": 6,
    };
    for (const [name, n] of Object.entries(counts)) expect(table(name).length).toBe(n);
    expect(jsonl("members.jsonl").length).toBe(40);
    expect(jsonl("providers.jsonl").length).toBe(12);
    const fees = table("fee_schedule.csv").length;
    expect(fees).toBeGreaterThanOrEqual(130);
    expect(fees).toBeLessThanOrEqual(150);
  });
});

describe("content rules", () => {
  const procs = table("procedures_fictional.csv");
  const codes = new Set(procs.map((r) => r.code));
  test("procedures: ZZ100..ZZ399 plus ZZ900, ZZ900 retired", () => {
    for (const c of codes) expect(c).toMatch(/^ZZ[0-9]{3}$/);
    expect(codes.size).toBe(40);
    for (const c of codes) if (c !== "ZZ900") expect(Number(c.slice(2))).toBeGreaterThanOrEqual(100);
    for (const c of codes) if (c !== "ZZ900") expect(Number(c.slice(2))).toBeLessThanOrEqual(399);
    expect(codes.has("ZZ900")).toBe(true);
    expect(procs.find((r) => r.code === "ZZ900")!.termination_date).not.toBe("");
    expect(procs.filter((r) => r.termination_date !== "").length).toBe(1);
  });
  test("ptp pairs: required rows, ZZ only, no reversed pair, no duplicate", () => {
    const pairs = table("ptp_pairs.csv");
    const row = (a: string, b: string) => pairs.find((r) => r.column1 === a && r.column2 === b);
    expect(row("ZZ120", "ZZ121")).toMatchObject({ effective_date: "2025-10-01", deletion_date: "", modifier_indicator: "0" });
    expect(row("ZZ130", "ZZ131")).toMatchObject({ effective_date: "2025-10-01", deletion_date: "2026-06-30", modifier_indicator: "1" });
    expect(row("ZZ140", "ZZ141")).toMatchObject({ effective_date: "2025-10-01", deletion_date: "", modifier_indicator: "1" });
    expect(row("ZZ150", "ZZ151")).toMatchObject({ effective_date: "2025-10-01", deletion_date: "2025-10-01", modifier_indicator: "9" });
    const keys = new Set<string>();
    for (const r of pairs) {
      expect(r.column1).toMatch(/^ZZ[0-9]{3}$/);
      expect(r.column2).toMatch(/^ZZ[0-9]{3}$/);
      expect(r.column1).not.toBe(r.column2);
      expect(codes.has(r.column1!) && codes.has(r.column2!)).toBe(true);
      expect(["0", "1", "9"]).toContain(r.modifier_indicator!);
      keys.add(`${r.column1}|${r.column2}`);
    }
    expect(keys.size).toBe(pairs.length);
    for (const r of pairs) expect(keys.has(`${r.column2}|${r.column1}`)).toBe(false);
  });
  test("bypass modifiers", () => {
    expect(table("bypass_modifiers.csv").map((r) => r.modifier)).toEqual(["XE", "XP", "XS", "XU"]);
  });
  test("unit limits: ZZ310 (6,3), ZZ900 (0,1), five of indicator 1 and of 3, one fixture code without a row", () => {
    const limits = table("unit_limits.csv");
    expect(limits.find((r) => r.code === "ZZ310")).toMatchObject({ limit: "6", adjudication_indicator: "3" });
    expect(limits.find((r) => r.code === "ZZ900")).toMatchObject({ limit: "0", adjudication_indicator: "1" });
    expect(limits.filter((r) => r.adjudication_indicator === "1").length).toBeGreaterThanOrEqual(5);
    expect(limits.filter((r) => r.adjudication_indicator === "3").length).toBeGreaterThanOrEqual(5);
    const limited = new Set(limits.map((r) => r.code));
    expect(limited.size).toBe(20);
    for (const c of limited) expect(codes.has(c!)).toBe(true);
    const fee = new Set(table("fee_schedule.csv").map((r) => r.code));
    expect([...fee].some((c) => c.startsWith("ZZ") && !limited.has(c))).toBe(true);
  });
  test("fee schedule: both classes per code, ZZ120 values, a 2026-07-01 change, cents are integers", () => {
    const fees = table("fee_schedule.csv");
    const at = (c: string, k: string, d: string) => fees.find((r) => r.code === c && r.rate_class === k && r.effective_date === d);
    expect(at("ZZ120", "nonfacility", "2025-10-01")!.fee_cents).toBe("18500");
    expect(at("ZZ120", "facility", "2025-10-01")!.fee_cents).toBe("11200");
    expect(fees.some((r) => r.effective_date === "2026-07-01")).toBe(true);
    for (const r of fees) {
      expect(["facility", "nonfacility"]).toContain(r.rate_class!);
      expect(r.fee_cents).toMatch(/^[1-9][0-9]*$/);
    }
    const byCode = new Map<string, Set<string>>();
    for (const r of fees) byCode.set(r.code!, (byCode.get(r.code!) ?? new Set()).add(r.rate_class!));
    for (const [, classes] of byCode) expect(classes.size).toBe(2);
    for (const r of fees) if (r.code!.startsWith("ZZ")) expect(codes.has(r.code!)).toBe(true);
    for (const c of ["G0008", "G0009", "G0438", "G0439", "G0101", "Q0091", "J0696", "J1100", "J3420", "A4253", "E0114"]) {
      expect(byCode.has(c)).toBe(true);
    }
  });
  test("pos rate class, benefits, appealable laws", () => {
    expect(table("pos_rate_class.csv").map((r) => `${r.pos}:${r.rate_class}`)).toEqual([
      "11:nonfacility", "12:nonfacility", "10:nonfacility", "02:facility", "21:facility", "22:facility", "23:facility", "19:facility",
    ]);
    const b = table("benefits.csv");
    expect(b.find((r) => r.plan_id === "QF-STANDARD" && r.network === "in")).toMatchObject({ deductible_cents: "50000", coinsurance_bps: "2000" });
    expect(b.find((r) => r.plan_id === "QF-STANDARD" && r.network === "out")).toMatchObject({ deductible_cents: "100000", coinsurance_bps: "3500" });
    expect(b.find((r) => r.plan_id === "QF-PLUS" && r.network === "in")).toMatchObject({ deductible_cents: "25000", coinsurance_bps: "1000" });
    expect(b.find((r) => r.plan_id === "QF-PLUS" && r.network === "out")).toMatchObject({ deductible_cents: "50000", coinsurance_bps: "3000" });
    const a = table("appealable_laws.csv");
    expect(a.map((r) => `${r.law}:${r.appealable}:${r.evidence_field}`)).toEqual([
      "ADJ-1:yes:proof_of_receipt_date", "ADJ-4:yes:coverage_correction", "EDT-2:no:", "EDT-1:no:", "EDT-3:yes:units_correction", "ADJ-2:yes:pos_correction",
    ]);
  });
  test("reason codes: 16, the named ones, ours not X12", () => {
    const r = table("reason_codes.csv");
    const ids = r.map((x) => x.code);
    expect(ids).toEqual([
      "INTK-001", "INTK-002", "INTK-003", "CODE-010", "CODE-011", "CODE-012", "PLAN-110", "PLAN-111", "PLAN-112",
      "PLAN-129", "PLAN-130", "PLAN-131", "PLAN-145", "PLAN-301", "MEMB-201", "MEMB-202",
    ]);
    for (const x of r) expect(x.code!.startsWith(x.group + "-")).toBe(true);
    for (const x of r) expect(x.law).toMatch(/^[A-Z]+-[0-9]$/);
  });
  test("members: ZZM ids, no names, the age spread, leap days, one death, one coverage end", () => {
    const m = jsonl("members.jsonl");
    expect(Object.keys(m[0]!)).toEqual(["member_id", "dob", "plan_id", "coverage_start", "coverage_end", "date_of_death", "deductible_met_cents", "sex"]  /* sex: DATA.md §9, data review R1 F-2 */);
    expect(new Set(m.map((x) => x.member_id)).size).toBe(40);
    for (const x of m) expect(x.member_id).toMatch(/^ZZM[0-9]{9}$/);
    expect(m.some((x) => x.member_id === "ZZM000000042")).toBe(true);
    expect(m.filter((x) => String(x.dob).endsWith("-02-29")).length).toBeGreaterThanOrEqual(2);
    expect(m.filter((x) => x.date_of_death !== null).length).toBe(1);
    expect(m.filter((x) => x.coverage_end !== null).length).toBe(1);
    const ref = new Date("2026-06-15T00:00:00Z");
    const age = (dob: string) => {
      const d = new Date(dob + "T00:00:00Z");
      let a = ref.getUTCFullYear() - d.getUTCFullYear();
      if (ref.getUTCMonth() < d.getUTCMonth() || (ref.getUTCMonth() === d.getUTCMonth() && ref.getUTCDate() < d.getUTCDate())) a--;
      return a;
    };
    const ages = new Set(m.map((x) => age(String(x.dob))));
    for (const want of [0, 1, 9, 14, 15, 17, 18, 64, 65, 90]) expect(ages.has(want)).toBe(true);
    for (const x of m) expect(["QF-STANDARD", "QF-PLUS"]).toContain(x.plan_id as string);
    for (const x of m) expect(Object.keys(x).some((k) => /name|address|phone|email/i  /* sex allowed: DATA.md §9, data review R1 F-2 */.test(k))).toBe(false);
  });
  test("providers: 12, the audit pair, fictional NPIs only", () => {
    const p = jsonl("providers.jsonl");
    expect(p.map((x) => x.npi)).toEqual(Array.from({ length: 12 }, (_, i) => fictionalNpi(i + 1)));
    expect(p.some((x) => x.npi === "1900000028") && p.some((x) => x.npi === "1900000036")).toBe(true);
    for (const x of p) expect(["in", "out"]).toContain(x.network as string);
    expect(p.filter((x) => x.network === "in").length).toBeGreaterThan(0);
    expect(p.filter((x) => x.network === "out").length).toBeGreaterThan(0);
  });
});

// DATA.md §7.8 (new cell 1.2b/1.4 rule): the 3500 bps out-of-network half-cent witness needs members who have met the
// 100000 deductible. §7.8 says §3 asks for 2 such members; §3 line 106 says "at least 2". Asserted as exactly 2.
describe("members and deductibles (DATA.md:106, §7.8)", () => {
  test("exactly 2 QF-STANDARD members have met the 100000 out-of-network deductible (new)", () => {
    const met = jsonl("members.jsonl").filter((m) => m.plan_id === "QF-STANDARD" && Number(m.deductible_met_cents) >= 100_000);
    expect(met.length).toBe(2);
  });
});

// Data review W3-F-1: ADJ-3 starts every claim from the deductible left and never carries what a claim used (R-22), so a member
// who starts below the deductible and has many claims pays it again on each claim. Most members start with it met.
describe("most members start with the deductible met (W3-F-1)", () => {
  const ded = (plan: string, network: string): number => Number(table("benefits.csv").find((b) => b.plan_id === plan && b.network === network)!.deductible_cents);
  const settled = (m: Record<string, unknown>): boolean => {
    const plan = String(m.plan_id);
    return Number(m.deductible_met_cents) >= ded(plan, "in") && (plan === "QF-STANDARD" || Number(m.deductible_met_cents) >= ded(plan, "out"));
  };
  test("36 of 40 members have met the deductible of every row they can use; 4 have not", () => {
    const members = jsonl("members.jsonl");
    expect(members.filter(settled).length).toBe(36);
    expect(members.filter((m) => !settled(m)).length).toBe(4);
  });
  test("no met amount is above the highest deductible of the plan", () => {
    for (const m of jsonl("members.jsonl")) expect(Number(m.deductible_met_cents)).toBeLessThanOrEqual(Math.max(ded(String(m.plan_id), "in"), ded(String(m.plan_id), "out")));
  });
});

describe("the scenario table (data review W3-F-7)", () => {
  test("a colon check (Z1211) is never by video: no scenario row allows it at place of service 02 or 10", () => {
    const rows = buildScenarios()["scenarios.csv"]!.split("\n").filter((l) => l !== "" && !l.startsWith("#")).slice(1).map((l) => l.split(","));
    const colon = rows.filter((r) => r[2]!.split("|").includes("Z1211"));
    expect(colon.length).toBeGreaterThan(0);
    for (const r of colon) expect(r[6]!.split("|").filter((p) => p === "02" || p === "10")).toEqual([]);
  });
});

test("committed data/plan files equal the generator output (no hand drift)", () => {
  for (const [name, text] of Object.entries(plan)) expect(readFileSync(join(PLAN_DIR, name), "utf8")).toBe(text);
});
