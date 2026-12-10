// Generates the 11 fictional plan tables and the scenario table of DATA.md section 3 into data/plan/ (cell 1.3, law G-3).
// Build-side only; never ships to learners. Deterministic: no clock, no randomness.
//   bun tools/gen-plan.ts            write data/plan/*
//   bun tools/gen-plan.ts --check    fail if data/plan/* differs from the generator
// Every procedure is HCPCS Level II (vendored in data/hcpcs) or fictional ZZnnn. No CPT, NCCI, MUE or X12 content.

import { mkdirSync, readFileSync, writeFileSync } from "node:fs";
import { join, resolve } from "node:path";
import { fictionalNpi, memberId } from "./ids";
import { SCENARIO_HEADER, scenarioRows, STORIES } from "./scenarios";

const BANNER = "# FICTIONAL. Quillfeather Health Plan is not a real plan. Not CMS, NCCI, MUE or X12 data.";
const BASE_DATE = "2025-10-01";
const FEE_CHANGE_DATE = "2026-07-01";

export type Plan = Record<string, string>;

const csv = (header: string[], rows: (string | number)[][]): string =>
  [BANNER, header.join(","), ...rows.map((r) => r.join(","))].join("\n") + "\n";
const jsonl = (rows: object[]): string => rows.map((r) => JSON.stringify(r)).join("\n") + "\n";

// 39 fictional codes in ZZ100..ZZ399, plus the retired ZZ900.
const ZZ_ACTIVE = [
  "ZZ100", "ZZ101", "ZZ102", "ZZ103", "ZZ110", "ZZ111", "ZZ112", "ZZ120", "ZZ121", "ZZ122", "ZZ123", "ZZ130", "ZZ131",
  "ZZ132", "ZZ140", "ZZ141", "ZZ142", "ZZ150", "ZZ151", "ZZ152", "ZZ200", "ZZ201", "ZZ202", "ZZ203", "ZZ210", "ZZ211",
  "ZZ220", "ZZ221", "ZZ300", "ZZ301", "ZZ302", "ZZ303", "ZZ310", "ZZ311", "ZZ312", "ZZ320", "ZZ321", "ZZ330", "ZZ390",
];
// Active Level II codes in the vendored January 2027 file (checked, none terminated).
const HCPCS_FIXTURE = [
  "G0008", "G0009", "G0438", "G0439", "G0101", "Q0091", "J0696", "J1100", "J3420", "A4253", "E0114", "A4206", "A4310",
  "E0100", "G0102", "G0103", "J1815", "J2270", "L1830", "Q0092", "A4550", "E0105", "G0121", "J0120", "V2020",
];
// Fixture ZZ codes that get fees: all active ones except these nine (ZZ310 stays, ZZ390 has no unit-limit row either).
const NO_FEE = new Set(["ZZ390", "ZZ330", "ZZ321", "ZZ320", "ZZ312", "ZZ311", "ZZ303", "ZZ302", "ZZ152"]);

const CATEGORY = ["office procedure", "minor procedure", "diagnostic service", "therapy service", "screening service"];

function procedures(): string {
  const rows = ZZ_ACTIVE.map((c, i) => [c, `${CATEGORY[i % 5]} level ${1 + (i % 4)} fictional`, BASE_DATE, ""]);
  rows.push(["ZZ900", "retired service fictional", "2024-01-01", "2026-09-30"]);
  return csv(["code", "description", "effective_date", "termination_date"], rows);
}

function ptpPairs(): string {
  const rows: string[][] = [
    ["ZZ120", "ZZ121", BASE_DATE, "", "0", "fictional bundle never bypassed"],
    ["ZZ130", "ZZ131", BASE_DATE, "2026-06-30", "1", "fictional bundle deleted mid period"],
    ["ZZ140", "ZZ141", BASE_DATE, "", "1", "fictional bundle bypass allowed"],
    ["ZZ150", "ZZ151", BASE_DATE, BASE_DATE, "9", "fictional bundle deleted on its first day"],
  ];
  const used = new Set(["ZZ120", "ZZ121", "ZZ130", "ZZ131", "ZZ140", "ZZ141", "ZZ150", "ZZ151", "ZZ310"]);
  const pool = ZZ_ACTIVE.filter((c) => !used.has(c)); // 30 codes
  for (let i = 0; i < 26; i++) {
    const eff = i % 5 === 4 ? "2026-01-01" : BASE_DATE;
    const del = i % 9 === 8 ? "2026-03-31" : "";
    rows.push([pool[i]!, pool[i + 1]!, eff, del, i % 3 === 0 ? "0" : "1", `fictional bundle rule ${i + 5}`]);
  }
  return csv(["column1", "column2", "effective_date", "deletion_date", "modifier_indicator", "rationale"], rows);
}

function unitLimits(): string {
  const codes = ["ZZ100", "ZZ101", "ZZ102", "ZZ103", "ZZ110", "ZZ111", "ZZ112", "ZZ122", "ZZ123", "ZZ132", "ZZ142",
    "ZZ152", "ZZ200", "ZZ201", "ZZ202", "ZZ203", "ZZ210", "ZZ211"]; // ZZ390 deliberately has no row
  const rows: (string | number)[][] = codes.map((c, i) => [c, 1 + (i % 8), [1, 3, 2][i % 3]!, `fictional limit rule ${i + 1}`]);
  rows.push(["ZZ310", 6, 3, "fictional limit summed across lines on a date of service"]);
  rows.push(["ZZ900", 0, 1, "fictional retired service limit of zero"]);
  return csv(["code", "limit", "adjudication_indicator", "rationale"], rows);
}

// Hand-set Level II fees (nonfacility, facility) in rough proportion to the service (data review R1, F-6). The ZZ codes
// walk a 600-cent ladder in a fixed order, so no value repeats across unrelated codes.
const HCPCS_FEES: Record<string, [number, number]> = {
  G0008: [2300, 1500], G0009: [2600, 1700], G0438: [17900, 12100], G0439: [11800, 8000], G0101: [4400, 3100],
  Q0091: [3700, 2600], J0696: [700, 500], J1100: [600, 400], J3420: [500, 350], J0120: [900, 650], J1815: [1900, 1300],
  J2270: [800, 550], A4253: [3300, 2300], A4206: [300, 200], A4310: [2150, 1500], E0114: [3800, 2700], E0100: [2200, 1500],
  E0105: [3400, 2400], L1830: [6900, 4800], Q0092: [7900, 5500], A4550: [4600, 3200], G0102: [3200, 2200],
  G0103: [2100, 1400], G0121: [38500, 26500], V2020: [5900, 4100],
};
const MAX_CODES_PER_FEE = 3;

function feeSchedule(): string {
  const zz = ZZ_ACTIVE.filter((c) => !NO_FEE.has(c));
  const pairs: [string, number, number][] = HCPCS_FIXTURE.map((c) => [c, ...HCPCS_FEES[c]!]);
  zz.forEach((c, j) => {
    const nonfac = c === "ZZ120" ? 18500 : 3000 + ((j * 7 + 3) % 30) * 600;
    pairs.push([c, nonfac, c === "ZZ120" ? 11200 : Math.round((nonfac * 0.6) / 100) * 100]);
  });
  const rows: (string | number)[][] = [];
  pairs.forEach(([c, nonfac, fac]) => rows.push([c, "nonfacility", BASE_DATE, nonfac], [c, "facility", BASE_DATE, fac]));
  pairs.forEach(([c, nonfac, fac], i) => {
    if (i % 4 !== 1 || c === "ZZ120" || rows.length >= 140) return;
    rows.push([c, "nonfacility", FEE_CHANGE_DATE, Math.floor((nonfac * 105) / 100)]);
    rows.push([c, "facility", FEE_CHANGE_DATE, Math.floor((fac * 105) / 100)]);
  });
  const codesByFee = new Map<number, Set<string>>();
  for (const [c, , , cents] of rows) codesByFee.set(cents as number, (codesByFee.get(cents as number) ?? new Set()).add(c as string));
  for (const [cents, codes] of codesByFee) if (codes.size > MAX_CODES_PER_FEE) throw new Error(`fee ${cents} is shared by ${[...codes]}`);
  return csv(["code", "rate_class", "effective_date", "fee_cents"], rows);
}

const REASONS: [string, string, string, string][] = [
  ["INTK", "INTK-001", "Provider identifier fails its check", "INT-1"],
  ["INTK", "INTK-002", "Duplicate of a claim with a lower ID", "INT-2"],
  ["INTK", "INTK-003", "Amount or procedure code not in the tables", "INT-3"],
  ["CODE", "CODE-010", "Diagnosis not valid on date of service", "COD-3"],
  ["CODE", "CODE-011", "Diagnosis sequence or repeat", "COD-4"],
  ["CODE", "CODE-012", "Diagnosis conflicts with member age", "COD-5"],
  ["PLAN", "PLAN-110", "Service bundled into another line", "EDT-1"],
  ["PLAN", "PLAN-111", "Modifier does not bypass the bundle", "EDT-2"],
  ["PLAN", "PLAN-112", "Units over the limit", "EDT-3"],
  ["PLAN", "PLAN-129", "Filed after the timely filing limit", "ADJ-1"],
  ["PLAN", "PLAN-130", "No price for this place of service", "ADJ-2"],
  ["PLAN", "PLAN-131", "Not covered on date of service", "ADJ-4"],
  ["PLAN", "PLAN-145", "Billed above the fee schedule", "ADJ-2"],
  ["PLAN", "PLAN-301", "Appeal filed out of time", "APL-1"],
  ["MEMB", "MEMB-201", "Applied to member deductible", "ADJ-3"],
  ["MEMB", "MEMB-202", "Member coinsurance", "ADJ-3"],
];

// Ages on 2026-06-15 are listed beside each date of birth. 29 February births: 2000 and 2012.
const DOBS: string[] = [
  "2026-03-10", "2025-04-20", "2016-11-03", "2011-12-05", "2010-09-09", "2008-08-22", "2008-06-10", "1961-10-20",
  "1961-05-02", "1936-01-15", "2000-02-29", "2012-02-29", "1948-02-03", "1985-07-14", "1992-11-30", "1979-03-21",
  "2003-05-05", "1955-09-18", "1969-12-12", "1990-01-01", "2019-08-08", "2014-04-04", "1975-06-16", "1988-10-10",
  "1964-02-14", "1950-07-07", "1998-09-09", "1982-12-25", "1971-08-30", "2005-03-03", "1995-05-25", "1966-11-11",
  "1958-04-19", "1987-06-06", "2001-10-31", "1973-01-27", "1993-07-23", "1960-03-08", "1980-09-02", "2007-12-20",
];

// DATA.md section 3 and 7.8: exactly 2 QF-STANDARD members (adults, covered throughout the fixture period, alive,
// still enrolled) have met the 100000 out-of-network deductible, so the 3500 bps half-cent witness fits a small line.
const STANDARD_DEDUCTIBLE_MET = new Set([16, 19]);

// Data review W3-F-1. ADJ-3 starts every claim from the deductible left and never carries what one claim used to the next (R-22),
// so a member who starts below the deductible and has many claims pays it again on each. Most members therefore start with the
// deductible met: 50000, the QF-STANDARD in-network deductible and the QF-PLUS out-of-network one (a QF-PLUS member may go out,
// so 25000 would leave 25000 to be charged again on every out-of-network claim). Four members do not (index: amount met), and the
// fixture generator gives each of them one or two claims, so the deductible shows without being paid twice. Index 8 keeps its
// 25000: the adjudication test of R-22 reads it.
const FULL_DEDUCTIBLE_MET = 50000;
const DEDUCTIBLE_NOT_MET: Record<number, number> = { 8: 25000, 13: 0, 22: 40000, 26: 15000 };

function members(): string {
  const rows = DOBS.map((dob, i) => {
    const born2025on = dob >= "2025-01-01";
    const n = i === 39 ? 42 : i + 1; // ZZM000000042 is the worked example of G-3
    return {
      member_id: memberId(n),
      dob,
      plan_id: i % 3 === 2 ? "QF-PLUS" : "QF-STANDARD",
      coverage_start: born2025on ? dob : i % 7 === 6 ? "2026-01-01" : "2025-01-01",
      coverage_end: i === 15 ? "2026-05-31" : null,
      date_of_death: i === 12 ? "2026-03-15" : null,
      deductible_met_cents: STANDARD_DEDUCTIBLE_MET.has(i) ? 100000 : (DEDUCTIBLE_NOT_MET[i] ?? FULL_DEDUCTIBLE_MET),
      sex: i % 2 === 0 ? "F" : "M", // data review R1 (F-2): the scenario table's sex column checks against this
    };
  });
  return jsonl(rows);
}

function providers(): string {
  return jsonl(Array.from({ length: 12 }, (_, i) => ({ npi: fictionalNpi(i + 1), network: i % 4 === 3 ? "out" : "in" })));
}

// data/plan/scenarios.csv (DATA.md section 9). Kept apart from buildPlan(), whose eleven files DATA.md section 3 fixes.
export function buildScenarios(): Plan {
  const zz = ZZ_ACTIVE.map((code, i) => ({ code, category: CATEGORY[i % 5]! })).filter((z) => !NO_FEE.has(z.code));
  const quoted = STORIES.map(([id, story]) => [id, `"${story}"`]); // a story may hold commas
  return { "scenarios.csv": csv(SCENARIO_HEADER, scenarioRows(zz)), "scenario_stories.csv": csv(["scenario_id", "story"], quoted) };
}

export function buildPlan(): Plan {
  return {
    "procedures_fictional.csv": procedures(),
    "ptp_pairs.csv": ptpPairs(),
    "bypass_modifiers.csv": csv(["modifier"], [["XE"], ["XP"], ["XS"], ["XU"]]),
    "unit_limits.csv": unitLimits(),
    "fee_schedule.csv": feeSchedule(),
    "pos_rate_class.csv": csv(["pos", "rate_class"], [
      ["11", "nonfacility"], ["12", "nonfacility"], ["10", "nonfacility"], ["02", "facility"],
      ["21", "facility"], ["22", "facility"], ["23", "facility"], ["19", "facility"],
    ]),
    "benefits.csv": csv(["plan_id", "network", "deductible_cents", "coinsurance_bps"], [
      ["QF-STANDARD", "in", 50000, 2000], ["QF-STANDARD", "out", 100000, 3500],
      ["QF-PLUS", "in", 25000, 1000], ["QF-PLUS", "out", 50000, 3000],
    ]),
    "reason_codes.csv": csv(["group", "code", "text", "law"], REASONS),
    "appealable_laws.csv": csv(["law", "appealable", "evidence_field"], [
      ["ADJ-1", "yes", "proof_of_receipt_date"], ["ADJ-4", "yes", "coverage_correction"], ["EDT-2", "no", ""],
      ["EDT-1", "no", ""], ["EDT-3", "yes", "units_correction"], ["ADJ-2", "yes", "pos_correction"],
    ]),
    "members.jsonl": members(),
    "providers.jsonl": providers(),
  };
}

if (import.meta.main) {
  const dir = join(resolve(import.meta.dir, ".."), "data", "plan");
  const plan = { ...buildPlan(), ...buildScenarios() };
  if (process.argv.includes("--check")) {
    const bad = Object.entries(plan).filter(([name, text]) => {
      try { return readFileSync(join(dir, name), "utf8") !== text; } catch { return true; }
    });
    if (bad.length) { console.error("data/plan differs from generator: " + bad.map(([n]) => n).join(", ")); process.exit(1); }
    console.log("data/plan matches generator");
  } else {
    mkdirSync(dir, { recursive: true });
    for (const [name, text] of Object.entries(plan)) writeFileSync(join(dir, name), text);
    console.log(`wrote ${Object.keys(plan).length} files to data/plan`);
  }
}
