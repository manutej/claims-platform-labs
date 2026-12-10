// RED tests for cell 1.4: tools/gen-fixtures.ts (spec/DATA.md section 4), with the section 7 rulings applied.
//
// Contract under test:
//   bun tools/gen-fixtures.ts --seed <n> --out <dir>
//   writes exactly three files at the top of <dir>: claims.jsonl (236), labels.jsonl (236, same order),
//   appeals.jsonl (12). Each is canonical JSON Lines (keys sorted, no insignificant spaces, final newline; DATA.md §7.2).
//   Output is deterministic from the seed (same seed, same bytes).
//
// Every test first asserts the generator exited 0 (beforeEach), so a missing generator fails as an assertion
// (exit code 1 where 0 was expected), not as a module error.
//
// Assumptions, now ruled in DATA.md §7.2 and §7.1:
//   A1. claims.jsonl lines are claim-input records (contracts/claim-input.schema.json, the FHIR subset of
//       contracts/FHIR-MAPPING.md). Accessors below read the 16 paths of that mapping.
//   A2. labels.jsonl lines are {"case": ..., "claim_id": ...}: case is "clean" (200) or one of the 13 law IDs (36).
//   A3. appeals.jsonl lines are contracts/appeal.schema.json records.
//
// Oracle: the counts and required cases written in DATA.md section 4, the §7 rulings, and the laws in spec/ONTOLOGY.md.
// The generator's own output is never used as the expected value.

import { beforeAll, beforeEach, describe, expect, test } from "bun:test";
import { execFileSync } from "node:child_process";
import { existsSync, mkdtempSync, readFileSync, readdirSync, statSync } from "node:fs";
import { tmpdir } from "node:os";
import { join, resolve } from "node:path";
import { fictionalCheckDigit } from "./ids";

const REPO = resolve(import.meta.dir, "..");
const PLAN = join(REPO, "data", "plan");
const ICD = join(REPO, "data", "icd10cm");
const ACCEPTANCE = join(REPO, "acceptance");
const CONTRACTS = join(REPO, "contracts");
const SEED = 1;
const FY2027_START = "2026-10-01"; // DATA.md:83 and section 4: the FY2027 release is in force from this date
const EDGE_LAWS = [
  "INT-1", "INT-2", "INT-3", "COD-2", "COD-3", "COD-4", "COD-5", "EDT-1", "EDT-2", "EDT-3", "ADJ-1", "ADJ-2", "ADJ-4",
];
const AUDIT = new Set(["1900000028", "1900000036"]); // DATA.md §3 providers, AUD-1 (DATA.md §7.8)

// ---------- generator runner ----------

interface Gen {
  code: number | null;
  stderr: string;
  out: string;
}

function generate(seed: number): Gen {
  const out = mkdtempSync(join(tmpdir(), `gen-fixtures-${seed}-`));
  const proc = Bun.spawnSync(["bun", "tools/gen-fixtures.ts", "--seed", String(seed), "--out", out], {
    cwd: REPO,
    stdout: "pipe",
    stderr: "pipe",
  });
  return { code: proc.exitCode, stderr: proc.stderr.toString(), out };
}

// ---------- shapes (assumptions A1 to A3) ----------

interface Coding {
  coding: { code: string }[];
}
interface Item {
  sequence: number;
  servicedDate: string;
  productOrService: Coding;
  modifier?: Coding[];
  quantity: { value: number };
  net: { value: string };
  locationCodeableConcept: Coding;
}
interface Claim {
  resourceType: string;
  id: string;
  created: string;
  contained: { resourceType: string; identifier?: { value: string }[]; birthDate?: string }[];
  provider: { identifier: { value: string } };
  careTeam: { provider: { identifier: { value: string } } }[];
  diagnosis: { sequence: number; diagnosisCodeableConcept: Coding }[];
  item: Item[];
}

function loadJsonl(gen: Gen, name: string): unknown[] {
  expect(gen.code).toBe(0);
  const path = join(gen.out, name);
  expect(existsSync(path)).toBe(true);
  return readFileSync(path, "utf8")
    .split("\n")
    .filter((line) => line !== "")
    .map((line) => JSON.parse(line) as unknown);
}

function loadClaims(gen: Gen): Claim[] {
  return loadJsonl(gen, "claims.jsonl") as Claim[];
}

function loadLabelRows(gen: Gen): { case: string; claim_id: string }[] {
  return loadJsonl(gen, "labels.jsonl") as { case: string; claim_id: string }[];
}

function patient(c: Claim) {
  const p = c.contained.find((r) => r.resourceType === "Patient");
  expect(p).toBeDefined();
  return p!;
}
const memberOf = (c: Claim): string => patient(c).identifier![0]!.value;
const dobOf = (c: Claim): string => patient(c).birthDate!;
const billingNpi = (c: Claim): string => c.provider.identifier.value;
const renderingNpi = (c: Claim): string => c.careTeam[0]!.provider.identifier.value;
const rawDx = (c: Claim): string[] => c.diagnosis.map((d) => d.diagnosisCodeableConcept.coding[0]!.code);
// COD-1: trim, upper-case, remove one dot. A claim may write a diagnosis dotted or in lower case (W3-F-3); the checks below judge the code.
const canonicalDx = (raw: string): string => raw.trim().toUpperCase().replace(".", "");
const dxCodes = (c: Claim): string[] => rawDx(c).map(canonicalDx);
const procOf = (i: Item): string => i.productOrService.coding[0]!.code;
const modsOf = (i: Item): string[] => (i.modifier ?? []).map((m) => m.coding[0]!.code).sort();
const posOf = (i: Item): string => i.locationCodeableConcept.coding[0]!.code;
const claimDos = (c: Claim): string => c.item[0]!.servicedDate;
const cents = (i: Item): number => Math.round(Number(i.net.value) * 100);

// ---------- reference tables (vendored plan and ICD files; the generator's output is never the oracle) ----------

function csvRows(name: string): Record<string, string>[] {
  const lines = readFileSync(join(PLAN, name), "utf8").split("\n").filter((l) => l !== "" && !l.startsWith("#"));
  const [head, ...rows] = lines.map((l) => l.split(","));
  return rows.map((r) => Object.fromEntries(head!.map((h, i) => [h, r[i] ?? ""])));
}
function jsonlFile(name: string): Record<string, string | null>[] {
  return readFileSync(join(PLAN, name), "utf8")
    .split("\n")
    .filter((l) => l !== "")
    .map((l) => JSON.parse(l) as Record<string, string | null>);
}
function icdBillable(file: string): Set<string> {
  const lines = readFileSync(join(ICD, file), "utf8").split("\n").filter((l) => l !== "");
  return new Set(lines.slice(1).map((l) => l.split("\t")).filter((r) => r[2] === "1").map((r) => r[0]!));
}
const ICD_BILLABLE_FY26 = icdBillable("fy2026.tsv");
const ICD_BILLABLE_FY27 = icdBillable("fy2027.tsv");
const releaseBillable = (dos: string): Set<string> => (dos >= FY2027_START ? ICD_BILLABLE_FY27 : ICD_BILLABLE_FY26);

const PTP = csvRows("ptp_pairs.csv");
const UNIT_LIMITS = csvRows("unit_limits.csv");
const FEES = csvRows("fee_schedule.csv");
const POS_CLASS = csvRows("pos_rate_class.csv");
const BENEFITS = csvRows("benefits.csv");
const BYPASS = new Set(csvRows("bypass_modifiers.csv").map((r) => r.modifier!));
const MEMBERS = jsonlFile("members.jsonl");
const PROVIDERS = jsonlFile("providers.jsonl");
const networkOf = (npi: string): string | undefined => PROVIDERS.find((p) => p.npi === npi)?.network ?? undefined;
const memberRow = (c: Claim) => MEMBERS.find((m) => m.member_id === memberOf(c))!;

// Fee per DATA.md §7.7 and ADJ-2: the row for the code, the rate class of the line's POS, and the latest effective date
// on or before the date of service.
function feeFor(code: string, pos: string, dos: string): number | undefined {
  const rateClass = POS_CLASS.find((r) => r.pos === pos)?.rate_class;
  const row = FEES.filter((f) => f.code === code && f.rate_class === rateClass && f.effective_date! <= dos).sort((a, b) =>
    a.effective_date! < b.effective_date! ? 1 : -1,
  )[0];
  return row === undefined ? undefined : Number(row.fee_cents);
}
function allowedCents(i: Item, dos: string): number | undefined {
  const fee = feeFor(procOf(i), posOf(i), dos);
  return fee === undefined ? undefined : Math.min(cents(i), fee * i.quantity.value);
}

// PTP active on a date: effective on or before it, and not after the deletion date when one is set (ADJ/EDT-1).
const ptpActive = (p: Record<string, string>, dos: string): boolean =>
  p.effective_date! <= dos && (p.deletion_date === "" || dos <= p.deletion_date!);
const isCol2 = (i: Item): boolean => PTP.some((p) => p.column2 === procOf(i));
const hasCol2 = (c: Claim): boolean => c.item.some(isCol2);

// ---------- schema checks (DATA.md §7.1 and §7.2) ----------

const SCHEMA_SCRIPT = `
import json, sys
import jsonschema
validator = jsonschema.Draft202012Validator(json.load(open(sys.argv[1], encoding="utf-8")))
lines = [ln for ln in open(sys.argv[2], encoding="utf-8").read().split("\\n") if ln]
bad = []
for n, ln in enumerate(lines, 1):
    errs = sorted(validator.iter_errors(json.loads(ln)), key=lambda e: list(e.path))
    if errs:
        bad.append({"line": n, "error": errs[0].message})
print(json.dumps({"lines": len(lines), "bad": bad}))
`;

function schemaReport(schemaFile: string, dataFile: string): { lines: number; bad: { line: number; error: string }[] } {
  const raw = execFileSync("uv", ["run", "python", "-c", SCHEMA_SCRIPT, schemaFile, dataFile], {
    cwd: REPO,
    encoding: "utf8",
    stdio: ["ignore", "pipe", "pipe"],
  });
  return JSON.parse(raw) as { lines: number; bad: { line: number; error: string }[] };
}

// Canonical JSON (DATA.md §7.2, G-5): keys sorted at every level, no insignificant spaces.
function canonical(v: unknown): string {
  if (Array.isArray(v)) return `[${v.map(canonical).join(",")}]`;
  if (v !== null && typeof v === "object") {
    const o = v as Record<string, unknown>;
    return `{${Object.keys(o).sort().map((k) => `${JSON.stringify(k)}:${canonical(o[k])}`).join(",")}}`;
  }
  return JSON.stringify(v);
}

// ---------- date helpers ----------

const isLeap = (y: number): boolean => (y % 4 === 0 && y % 100 !== 0) || y % 400 === 0;
function addDays(iso: string, n: number): string {
  const d = new Date(`${iso}T00:00:00Z`);
  d.setUTCDate(d.getUTCDate() + n);
  return d.toISOString().slice(0, 10);
}
// ADJ-1: one calendar year; 29 February plus one year is 28 February.
function addOneYear(iso: string): string {
  const y = Number(iso.slice(0, 4)) + 1;
  let md = iso.slice(5);
  if (md === "02-29" && !isLeap(y)) md = "02-28";
  return `${y}-${md}`;
}
const daysBetween = (a: string, b: string): number => (Date.parse(`${b}T00:00:00Z`) - Date.parse(`${a}T00:00:00Z`)) / 86_400_000;
// COD-5: age is the number of birthdays reached on or before the DOS; 29 February birthdays fall on 1 March in common years.
function ageAt(dob: string, dos: string): number {
  const year = Number(dos.slice(0, 4));
  let md = dob.slice(5);
  if (md === "02-29" && !isLeap(year)) md = "03-01";
  const birthdayThisYear = `${year}-${md}`;
  return year - Number(dob.slice(0, 4)) - (dos < birthdayThisYear ? 1 : 0);
}

// ---------- the one generator run shared by the table tests ----------

let gen: Gen;
let claims: Claim[];
let labels: Map<string, string>;
let clean: Claim[];

// Every test needs the generator to have exited 0: a missing generator fails here, as an assertion, in every test.
beforeEach(() => {
  expect(gen.code).toBe(0);
});

beforeAll(() => {
  gen = generate(SEED);
  if (gen.code === 0) {
    claims = loadClaims(gen);
    labels = new Map(loadLabelRows(gen).map((r) => [r.claim_id, r.case]));
    clean = claims.filter((c) => labels.get(c.id) === "clean");
  } else {
    claims = [];
    labels = new Map();
    clean = [];
  }
});

const edge = (law: string): Claim[] => claims.filter((c) => labels.get(c.id) === law);

// ---------- counts and files (DATA.md section 4, §7.2) ----------

describe("counts and files (DATA.md section 4)", () => {
  test("claims.jsonl has 236 claims, ids CLM-2026-000001 to CLM-2026-000236 in file order (DATA.md:112, §7.2)", () => {
    expect(loadJsonl(gen, "claims.jsonl").length).toBe(236);
    expect(claims.map((c) => c.id)).toEqual(Array.from({ length: 236 }, (_, i) => `CLM-2026-${String(i + 1).padStart(6, "0")}`));
  });

  test("labels.jsonl has one label per claim, in claim order, 200 clean and 36 edge (DATA.md:112, :146, §7.2)", () => {
    const rows = loadLabelRows(gen);
    expect(rows.length).toBe(236);
    expect(rows.map((r) => r.claim_id)).toEqual(claims.map((c) => c.id));
    expect(rows.filter((r) => r.case === "clean").length).toBe(200);
    const others = rows.filter((r) => r.case !== "clean");
    expect(others.length).toBe(36);
    for (const r of others) expect(EDGE_LAWS).toContain(r.case);
  });

  test("appeals.jsonl has 12 appeals: 11 distinct IDs, the 12th a byte repeat of an earlier one (DATA.md:149, §7.2)", () => {
    const raw = readFileSync(join(gen.out, "appeals.jsonl"), "utf8").split("\n").filter((l) => l !== "");
    expect(raw.length).toBe(12);
    const ids = raw.map((l) => (JSON.parse(l) as { appeal_id: string }).appeal_id);
    expect(new Set(ids).size).toBe(11);
    expect(raw.slice(0, 11).includes(raw[11]!)).toBe(true);
    const report = schemaReport(join(CONTRACTS, "appeal.schema.json"), join(gen.out, "appeals.jsonl"));
    expect(report.bad).toEqual([]);
  });

  test("the output directory holds exactly the three files, each canonical JSON Lines (new, DATA.md §7.2)", () => {
    expect(readdirSync(gen.out).sort()).toEqual(["appeals.jsonl", "claims.jsonl", "labels.jsonl"]);
    for (const name of ["appeals.jsonl", "claims.jsonl", "labels.jsonl"]) {
      const text = readFileSync(join(gen.out, name), "utf8");
      expect(text.endsWith("\n")).toBe(true);
      for (const line of text.split("\n").filter((l) => l !== "")) expect(line).toBe(canonical(JSON.parse(line)));
    }
  });

  test("clean claims split 110 and 90 at 2026-10-01 (new, DATA.md:113, §7.6)", () => {
    expect(clean.length).toBe(200);
    expect(clean.filter((c) => claimDos(c) < FY2027_START).length).toBe(110);
    expect(clean.filter((c) => claimDos(c) >= FY2027_START).length).toBe(90);
  });

  test("every line of a claim has one date of service (new, DATA.md §7.2)", () => {
    for (const c of claims) for (const i of c.item) expect(i.servicedDate).toBe(claimDos(c));
  });
});

// ---------- table 1: the 200 clean claims (DATA.md:117-122) ----------

describe("clean claims: the four rows of the table at DATA.md:117-122", () => {
  test("Diagnoses: 1 to 4 per claim, each billable in the release for its date of service (DATA.md:119)", () => {
    expect(clean.length).toBe(200);
    for (const c of clean) {
      const dx = dxCodes(c);
      expect(dx.length).toBeGreaterThanOrEqual(1);
      expect(dx.length).toBeLessThanOrEqual(4);
      for (const code of dx) expect(releaseBillable(claimDos(c)).has(code)).toBe(true);
    }
  });

  test("Diagnoses: 40 to 60 distinct diagnosis codes in clean claims (new, DATA.md:119, §7.6)", () => {
    const distinct = new Set(clean.flatMap(dxCodes)).size;
    expect(distinct).toBeGreaterThanOrEqual(40);
    expect(distinct).toBeLessThanOrEqual(60);
  });

  test("Diagnoses: at least 30 claims carry a 7-character code (DATA.md:119)", () => {
    expect(clean.filter((c) => dxCodes(c).some((d) => d.length === 7)).length).toBeGreaterThanOrEqual(30);
  });

  test("Diagnoses: at least 8 claims carry a placeholder X, including T360X1A and W010XXA (DATA.md:119)", () => {
    const withX = clean.filter((c) => dxCodes(c).some((d) => d.includes("X")));
    expect(withX.length).toBeGreaterThanOrEqual(8);
    const codes = new Set(clean.flatMap(dxCodes));
    expect(codes.has("T360X1A")).toBe(true);
    expect(codes.has("W010XXA")).toBe(true);
  });

  test("Diagnoses: M722 before 2026-10-01 and M7221 on or after it, at least 3 each (DATA.md:119, §7.9)", () => {
    // §7.9: a single-release code is billable in exactly one release. The two named codes show both directions.
    const before = clean.filter((c) => claimDos(c) < FY2027_START && dxCodes(c).includes("M722")).length;
    const after = clean.filter((c) => claimDos(c) >= FY2027_START && dxCodes(c).includes("M7221")).length;
    expect(before).toBeGreaterThanOrEqual(3);
    expect(after).toBeGreaterThanOrEqual(3);
    expect(before + after).toBeGreaterThanOrEqual(6);
  });

  test("Procedures: 1 to 3 lines, and the codes used are exactly the 55 codes of fee_schedule.csv (DATA.md:120, §7.6)", () => {
    for (const c of clean) {
      expect(c.item.length).toBeGreaterThanOrEqual(1);
      expect(c.item.length).toBeLessThanOrEqual(3);
    }
    const feeCodes = new Set(FEES.map((f) => f.code!));
    expect(feeCodes.size).toBe(55);
    const hcpcs = [...feeCodes].filter((c) => !c.startsWith("ZZ"));
    const zz = [...feeCodes].filter((c) => c.startsWith("ZZ"));
    expect(hcpcs.length).toBe(25);
    expect(zz.length).toBe(30);
    const used = new Set(clean.flatMap((c) => c.item.map(procOf)));
    expect([...used].sort()).toEqual([...feeCodes].sort());
    const named = ["G0008", "G0009", "G0438", "G0439", "G0101", "Q0091", "J0696", "J1100", "J3420", "A4253", "E0114"];
    for (const code of named) expect(used.has(code)).toBe(true);
  });

  test("Realism: 0.60 to 1.40 of fee times units, both ends inclusive, and the two named pairings (DATA.md:121, §7.7)", () => {
    for (const c of clean) {
      for (const i of c.item) {
        const fee = feeFor(procOf(i), posOf(i), i.servicedDate);
        expect(fee).toBeDefined();
        const f = fee! * i.quantity.value;
        const billed = cents(i);
        expect(60 * f <= 100 * billed).toBe(true); // 0.60 * fee * units <= billed
        expect(100 * billed <= 140 * f).toBe(true); // billed <= 1.40 * fee * units
      }
    }
    // §7.7 injection with infection: every clean claim with J0696 carries N390, J189 or L03115 (at least one claim).
    const injection = clean.filter((c) => c.item.some((i) => procOf(i) === "J0696"));
    expect(injection.length).toBeGreaterThanOrEqual(1);
    for (const c of injection) expect(dxCodes(c).some((d) => ["N390", "J189", "L03115"].includes(d))).toBe(true);
    // §7.7 preventive visit: every clean claim with G0438 or G0439 has Z0000 as its first diagnosis (at least one claim).
    const wellness = clean.filter((c) => c.item.some((i) => ["G0438", "G0439"].includes(procOf(i))));
    expect(wellness.length).toBeGreaterThanOrEqual(1);
    for (const c of wellness) expect(dxCodes(c)[0]).toBe("Z0000");
  });

  test("Built-in positives: exactly 4 RT and LT pairs, as two one-line claims (DATA.md:122, §7.8)", () => {
    // §7.8: a pair is two one-line clean claims with the same member, rendering NPI, DOS, procedure, units and billed
    // amount, one with RT and one with LT. Counted across claims, not lines.
    const oneLine = clean.filter((c) => c.item.length === 1);
    const groups = new Map<string, Claim[]>();
    for (const c of oneLine) {
      const i = c.item[0]!;
      const key = [memberOf(c), renderingNpi(c), claimDos(c), procOf(i), i.quantity.value, cents(i)].join("|");
      groups.set(key, [...(groups.get(key) ?? []), c]);
    }
    let pairs = 0;
    for (const group of groups.values()) {
      const rt = group.filter((c) => modsOf(c.item[0]!).includes("RT")).length;
      const lt = group.filter((c) => modsOf(c.item[0]!).includes("LT")).length;
      pairs += rt * lt;
    }
    expect(pairs).toBe(4);
  });

  test("Built-in positives: exactly 12 clean claims from the two audit providers, 6 each, twins alike (DATA.md:122, §7.8)", () => {
    const mine = clean.filter((c) => AUDIT.has(billingNpi(c)) || AUDIT.has(renderingNpi(c)));
    expect(mine.length).toBe(12);
    const signature = (c: Claim) =>
      JSON.stringify([memberOf(c), c.item.map((i) => [i.servicedDate, procOf(i), i.quantity.value, cents(i), posOf(i)]), dxCodes(c)]);
    const sigs: Record<string, string[]> = {};
    for (const npi of AUDIT) {
      const theirs = clean.filter((c) => billingNpi(c) === npi);
      expect(theirs.length).toBe(6);
      for (const c of theirs) {
        expect(renderingNpi(c)).toBe(npi);
        // §7.8: one column-two line billed without its column-one partner, so nothing is denied.
        const codes = new Set(c.item.map(procOf));
        const orphan = c.item.filter((i) => PTP.some((p) => p.column2 === procOf(i) && !codes.has(p.column1!)));
        expect(orphan.length).toBe(1);
      }
      sigs[npi] = theirs.map(signature).sort();
    }
    // §7.8: XS on 6 of 6 for 1900000028, on 1 of 6 for 1900000036, on the column-two line.
    const xs = (npi: string): number =>
      clean.filter((c) => billingNpi(c) === npi && c.item.some((i) => isCol2(i) && modsOf(i).includes("XS"))).length;
    expect(xs("1900000028")).toBe(6);
    expect(xs("1900000036")).toBe(1);
    // §7.8: the twelve are otherwise the same six claims twice.
    expect(sigs["1900000028"]).toEqual(sigs["1900000036"]);
    // §7.8: no other provider reaches either AUD-1 threshold (bypass-saturation: 5 or more claims, 80 percent or more;
    // units-ceiling: 3 or more EDT-3 denials for one code).
    for (const p of PROVIDERS.map((x) => x.npi!).filter((n) => !AUDIT.has(n))) {
      const withCol2 = claims.filter((c) => billingNpi(c) === p && hasCol2(c));
      const bypass = withCol2.filter((c) => c.item.some((i) => isCol2(i) && modsOf(i).some((m) => BYPASS.has(m))));
      expect(bypass.length >= 5 && bypass.length / withCol2.length >= 0.8).toBe(false);
      const edt3 = edge("EDT-3").filter((c) => billingNpi(c) === p);
      const codes = new Set(edt3.flatMap((c) => c.item.map(procOf)));
      for (const code of codes) expect(edt3.filter((c) => c.item.some((i) => procOf(i) === code)).length).toBeLessThan(3);
    }
  });

  test("Built-in positives: exactly 3 clean claims received on the anniversary of the date of service (DATA.md:122, ADJ-1)", () => {
    expect(clean.filter((c) => c.created === addOneYear(claimDos(c))).length).toBe(3);
  });

  test("Built-in positives: exactly 6 one-line half-cent claims at 3500 bps, out of network, QF-STANDARD (DATA.md:122, G-2, §7.8)", () => {
    expect(BENEFITS.some((b) => b.coinsurance_bps === "3500" && b.plan_id === "QF-STANDARD")).toBe(true);
    // §7.8: in every claim, billing and rendering NPI are in the same network.
    for (const c of clean) expect(networkOf(billingNpi(c))).toBe(networkOf(renderingNpi(c)));
    const outOfNetwork = (c: Claim): boolean => networkOf(billingNpi(c)) === "out" && networkOf(renderingNpi(c)) === "out";
    // §7.8: member on QF-STANDARD with deductible_met_cents at least 100000; allowed = min(billed, fee * units);
    // (allowed * 3500) mod 10000 = 5000.
    const halfCent = clean.filter((c) => {
      if (c.item.length !== 1) return false;
      const m = memberRow(c);
      if (m.plan_id !== "QF-STANDARD" || Number(m.deductible_met_cents) < 100_000 || !outOfNetwork(c)) return false;
      const allowed = allowedCents(c.item[0]!, claimDos(c));
      return allowed !== undefined && (allowed * 3500) % 10_000 === 5_000;
    });
    expect(halfCent.length).toBe(6);
    // §7.8: no other clean claim puts a QF-STANDARD member with an out-of-network provider.
    const other = clean.filter(
      (c) => memberRow(c).plan_id === "QF-STANDARD" && (networkOf(billingNpi(c)) === "out" || networkOf(renderingNpi(c)) === "out") && !halfCent.includes(c),
    );
    expect(other.length).toBe(0);
  });

  test("Built-in positives: clean lines at POS 10, 02 and 22 (DATA.md:122, ADJ-2)", () => {
    const pos = new Set(clean.flatMap((c) => c.item.map(posOf)));
    for (const code of ["10", "02", "22"]) expect(pos.has(code)).toBe(true);
  });

  test("Built-in positives: a deleted pair billed after its deletion date passes (DATA.md:122, EDT-1)", () => {
    const deleted = PTP.filter((p) => p.deletion_date !== "");
    const billedAfter = clean.some((c) =>
      deleted.some((p) => {
        const codes = new Set(c.item.map(procOf));
        return codes.has(p.column1!) && codes.has(p.column2!) && claimDos(c) > p.deletion_date!;
      }),
    );
    expect(billedAfter).toBe(true);
  });

  test("Built-in positives: XU on ZZ150 with ZZ151 after 2025-10-01 is clean (new, DATA.md:122, §7.3)", () => {
    const pair = PTP.find((p) => p.column1 === "ZZ150" && p.column2 === "ZZ151")!;
    expect(pair.deletion_date).toBe("2025-10-01");
    expect(
      clean.some((c) => {
        const codes = new Set(c.item.map(procOf));
        return codes.has("ZZ150") && codes.has("ZZ151") && claimDos(c) > "2025-10-01" && c.item.some((i) => modsOf(i).includes("XU"));
      }),
    ).toBe(true);
  });

  test("Built-in positives: a legitimate bypass on an indicator-1 pair (DATA.md:122, EDT-2)", () => {
    const bypassPairs = PTP.filter((p) => p.modifier_indicator === "1");
    const found = clean.some((c) =>
      bypassPairs.some((p) => {
        const col2 = c.item.find((i) => procOf(i) === p.column2 && modsOf(i).some((m) => BYPASS.has(m)));
        return col2 !== undefined && c.item.some((i) => procOf(i) === p.column1);
      }),
    );
    expect(found).toBe(true);
  });

  test("Built-in positives: unit totals exactly at a limit (DATA.md:122, EDT-3)", () => {
    const atLimit = clean.some((c) =>
      UNIT_LIMITS.some((lim) => {
        const total = c.item.filter((i) => procOf(i) === lim.code).reduce((s, i) => s + i.quantity.value, 0);
        return total > 0 && total === Number(lim.limit);
      }),
    );
    expect(atLimit).toBe(true);
  });
});

// ---------- table 2: the 36 edge cases (DATA.md:126-140), one test per row ----------

describe("edge cases: the thirteen rows of the table at DATA.md:126-140", () => {
  test("INT-1 (3): wrong check digit, leading 3, and nine digits (DATA.md:128)", () => {
    const rows = edge("INT-1");
    expect(rows.length).toBe(3);
    const npis = rows.flatMap((c) => [billingNpi(c), renderingNpi(c)]);
    expect(npis.some((n) => n.length === 10 && (n[0] === "1" || n[0] === "2") && n[9] !== String(fictionalCheckDigit(n.slice(0, 9))))).toBe(true);
    expect(npis.some((n) => n[0] === "3")).toBe(true);
    expect(npis.some((n) => n.length === 9)).toBe(true);
  });

  test("INT-2 (2): two exact duplicates of clean claims, line by line (DATA.md:129)", () => {
    const rows = edge("INT-2");
    expect(rows.length).toBe(2);
    const key = (c: Claim, i: Item): string =>
      [memberOf(c), renderingNpi(c), i.servicedDate, procOf(i), modsOf(i).join("|"), i.quantity.value, cents(i)].join("/");
    const cleanKeys = new Set(clean.flatMap((c) => c.item.map((i) => key(c, i))));
    for (const c of rows) for (const i of c.item) expect(cleanKeys.has(key(c, i))).toBe(true);
  });

  test("INT-3 (4): \"185.005\", Z9999, G9999X and C5271 on 2026-01-15 (DATA.md:130)", () => {
    const rows = edge("INT-3");
    expect(rows.length).toBe(4);
    expect(rows.some((c) => c.item.some((i) => i.net.value === "185.005"))).toBe(true);
    const procs = rows.flatMap((c) => c.item.map((i) => ({ code: procOf(i), dos: i.servicedDate })));
    expect(procs.some((p) => p.code === "Z9999")).toBe(true);
    expect(procs.some((p) => p.code === "G9999X")).toBe(true);
    expect(procs.some((p) => p.code === "C5271" && p.dos === "2026-01-15")).toBe(true);
  });

  test("COD-2 (3): S72001, T360X1 and A00 (headers, DATA.md:131)", () => {
    const rows = edge("COD-2");
    expect(rows.length).toBe(3);
    const dx = new Set(rows.flatMap(dxCodes));
    for (const code of ["S72001", "T360X1", "A00"]) expect(dx.has(code)).toBe(true);
  });

  test("COD-3 (4): M722 on 2026-10-01, I420 on 2026-11-15, M7221 on 2026-09-30, I4201 on 2026-08-20 (DATA.md:132)", () => {
    const rows = edge("COD-3");
    expect(rows.length).toBe(4);
    const cases: [string, string][] = [
      ["M722", "2026-10-01"],
      ["I420", "2026-11-15"],
      ["M7221", "2026-09-30"],
      ["I4201", "2026-08-20"],
    ];
    for (const [code, dos] of cases) {
      expect(rows.some((c) => dxCodes(c).includes(code) && c.item.some((i) => i.servicedDate === dos))).toBe(true);
    }
  });

  test("COD-4 (2): external cause first, and a repeated code (DATA.md:133)", () => {
    const rows = edge("COD-4");
    expect(rows.length).toBe(2);
    expect(rows.some((c) => /^[VWXY]/.test(dxCodes(c)[0] ?? ""))).toBe(true);
    expect(rows.some((c) => new Set(dxCodes(c)).size < dxCodes(c).length)).toBe(true);
  });

  test("COD-5 (3): Z00129 at 18, Z3800 at 1, O0900 at 65 (DATA.md:134)", () => {
    const rows = edge("COD-5");
    expect(rows.length).toBe(3);
    const ages = (code: string): number[] =>
      rows.filter((c) => dxCodes(c).includes(code)).map((c) => ageAt(dobOf(c), claimDos(c)));
    expect(ages("Z00129")).toContain(18);
    expect(ages("Z3800")).toContain(1);
    expect(ages("O0900")).toContain(65);
  });

  test("EDT-1 (3): column two denied under three different pairs (DATA.md:135)", () => {
    const rows = edge("EDT-1");
    expect(rows.length).toBe(3);
    const denied = new Set<string>();
    for (const c of rows) {
      const codes = new Set(c.item.map(procOf));
      for (const p of PTP) {
        if (codes.has(p.column1!) && codes.has(p.column2!) && ptpActive(p, claimDos(c))) denied.add(`${p.column1}>${p.column2}`);
      }
    }
    expect(denied.size).toBe(3);
  });

  test("EDT-2 (2): XS on an indicator-0 pair, and XU on ZZ150 with ZZ151 on 2025-10-01, are both denied (DATA.md:136, §7.3)", () => {
    // §7.3: EDT-2 count stays 2; every edge case is a refusal. XU on ZZ150/ZZ151 is the one day that pair is active;
    // indicator 9 grants nothing (ONTOLOGY EDT-2).
    const rows = edge("EDT-2");
    expect(rows.length).toBe(2);
    const xs0 = rows.some(
      (c) =>
        PTP.some(
          (p) =>
            p.modifier_indicator === "0" &&
            new Set(c.item.map(procOf)).has(p.column1!) &&
            new Set(c.item.map(procOf)).has(p.column2!) &&
            ptpActive(p, claimDos(c)) &&
            c.item.some((i) => modsOf(i).includes("XS")),
        ),
    );
    expect(xs0).toBe(true);
    expect(
      rows.some(
        (c) =>
          claimDos(c) === "2025-10-01" &&
          new Set(c.item.map(procOf)).has("ZZ150") &&
          new Set(c.item.map(procOf)).has("ZZ151") &&
          c.item.some((i) => modsOf(i).includes("XU")),
      ),
    ).toBe(true);
  });

  test("EDT-3 (5): three ZZ310 claims over 6 units, ZZ900 at 1 unit, an indicator-1 line over its limit (DATA.md:137)", () => {
    const rows = edge("EDT-3");
    expect(rows.length).toBe(5);
    const zz310 = rows.filter((c) => c.item.some((i) => procOf(i) === "ZZ310"));
    expect(zz310.length).toBe(3);
    expect(zz310.some((c) => c.item.filter((i) => procOf(i) === "ZZ310").map((i) => i.quantity.value).join("+") === "4+4+4")).toBe(true);
    expect(rows.some((c) => c.item.some((i) => procOf(i) === "ZZ900" && i.quantity.value === 1))).toBe(true);
    const indicator1 = new Set(UNIT_LIMITS.filter((u) => u.adjudication_indicator === "1").map((u) => u.code));
    expect(
      rows.some((c) => {
        const over = c.item.find((i) => indicator1.has(procOf(i)) && i.quantity.value > Number(UNIT_LIMITS.find((u) => u.code === procOf(i))!.limit));
        return over !== undefined && c.item.some((i) => i !== over && indicator1.has(procOf(i)));
      }),
    ).toBe(true);
  });

  test("ADJ-1 (2): received one day late, and received 400 days after the date of service (DATA.md:138)", () => {
    const rows = edge("ADJ-1");
    expect(rows.length).toBe(2);
    expect(rows.some((c) => daysBetween(addOneYear(claimDos(c)), c.created) === 1)).toBe(true);
    expect(rows.some((c) => daysBetween(claimDos(c), c.created) === 400)).toBe(true);
  });

  test("ADJ-2 (1): place of service 98, which is not in the table (DATA.md:139)", () => {
    const rows = edge("ADJ-2");
    expect(rows.length).toBe(1);
    expect(rows.some((c) => c.item.some((i) => posOf(i) === "98"))).toBe(true);
  });

  test("ADJ-4 (2): after the date of death, and after the coverage end (DATA.md:140)", () => {
    const rows = edge("ADJ-4");
    expect(rows.length).toBe(2);
    expect(rows.some((c) => memberRow(c).date_of_death !== null && claimDos(c) > memberRow(c).date_of_death!)).toBe(true);
    expect(rows.some((c) => memberRow(c).coverage_end !== null && claimDos(c) > memberRow(c).coverage_end!)).toBe(true);
  });
});

// ---------- the deductible (data review W3-F-1, ADJ-3) ----------

// ADJ-3 starts every claim from `deductible_cents - deductible_met_cents` and never carries what a claim used to the next
// one (R-22). So a member whose claims each take the deductible again pays it several times over. This replays the rule
// over the claims that can reach a payable line (clean claims and the three EDT edge cases; a claim refused at intake,
// coding or by ADJ-1, ADJ-2 or ADJ-4 has no payable line) and adds up what each member would pay as deductible.
interface DeductibleRow { member: string; taken: number; left: number; claims: number }

function deductibleRows(): DeductibleRow[] {
  const rows = new Map<string, DeductibleRow>();
  for (const c of claims) {
    const label = labels.get(c.id)!;
    if (label !== "clean" && !label.startsWith("EDT-")) continue;
    const m = memberRow(c);
    const benefit = BENEFITS.find((b) => b.plan_id === m.plan_id && b.network === (networkOf(renderingNpi(c)) ?? "out"))!;
    const remaining = Math.max(0, Number(benefit.deductible_cents) - Number(m.deductible_met_cents));
    const allowed = c.item.reduce((sum, i) => sum + (allowedCents(i, claimDos(c)) ?? 0), 0);
    const row = rows.get(memberOf(c)) ?? { member: memberOf(c), taken: 0, left: Infinity, claims: 0 };
    row.taken += Math.min(remaining, allowed);
    row.left = Math.min(row.left, remaining); // a member who uses two networks is held to the smaller amount left
    row.claims += 1;
    rows.set(memberOf(c), row);
  }
  return [...rows.values()];
}

describe("the deductible is paid once (data review W3-F-1, ADJ-3, R-22)", () => {
  test("no member's summed MEMB-201 over the batch exceeds the deductible they have left", () => {
    const over = deductibleRows().filter((r) => r.taken > r.left);
    expect(over.map((r) => `${r.member}: ${r.claims} claims take ${r.taken} of ${r.left} left`)).toEqual([]);
  });

  test("most members start with the deductible met; the few who do not have one or two claims (W3-F-1)", () => {
    const unmet = MEMBERS.filter((m) => {
      const need = BENEFITS.filter((b) => b.plan_id === m.plan_id && (m.plan_id === "QF-PLUS" || b.network === "in"));
      return need.some((b) => Number(m.deductible_met_cents) < Number(b.deductible_cents));
    });
    expect(unmet.length).toBeGreaterThanOrEqual(3);
    expect(unmet.length).toBeLessThanOrEqual(4);
    for (const m of unmet) {
      const mine = claims.filter((c) => memberOf(c) === m.member_id);
      expect(mine.length).toBeGreaterThanOrEqual(1);
      expect(mine.length).toBeLessThanOrEqual(2);
    }
    // The deductible still shows somewhere: at least one claim of an unmet member allows more than the deductible left.
    const rows = deductibleRows().filter((r) => unmet.some((m) => m.member_id === r.member));
    expect(rows.some((r) => r.taken > 0)).toBe(true);
  });
});

// ---------- data review W3: the other should-fix findings ----------

describe("data review W3 (F-3 to F-9)", () => {
  const appeals = (): { appeal_id: string; claim_id: string; line: number; decision_date: string; filed_date: string; evidence: Record<string, unknown> }[] =>
    loadJsonl(gen, "appeals.jsonl") as never;
  const claimById = (id: string): Claim => claims.find((c) => c.id === id)!;
  const SCENARIOS = csvRows("scenarios.csv");
  const metEverything = (m: Record<string, string | null>): boolean =>
    BENEFITS.filter((b) => b.plan_id === m.plan_id && (m.plan_id === "QF-PLUS" || b.network === "in")).every((b) => Number(m.deductible_met_cents) >= Number(b.deductible_cents));

  test("W3-F-3: about 30 claims write a diagnosis dotted or in lower case, and the two example claims write it as the examples do", () => {
    const written = claims.filter((c) => rawDx(c).some((r) => r !== canonicalDx(r)));
    expect(written.length).toBeGreaterThanOrEqual(28);
    expect(written.length).toBeLessThanOrEqual(40);
    const raws = written.flatMap(rawDx);
    expect(raws.some((r) => r.includes("."))).toBe(true);
    expect(raws.some((r) => r !== r.toUpperCase())).toBe(true);
    for (const name of ["claim.01.json", "claim.02.json"]) {
      const example = JSON.parse(readFileSync(join(CONTRACTS, "examples", name), "utf8")) as { claim_id: string; diagnoses: { raw: string }[] };
      expect(example.diagnoses.map((d) => d.raw)).toEqual(rawDx(claimById(example.claim_id)));
      expect(example.diagnoses.some((d) => d.raw !== canonicalDx(d.raw))).toBe(true);
    }
    for (const c of clean.filter((x) => AUDIT.has(billingNpi(x)))) expect(rawDx(c)).toEqual(dxCodes(c)); // the twins stay canonical
  });

  test("W3-F-4: the first appeal is on a claim of a member who has met the deductible, so overturning it can pay", () => {
    const first = appeals()[0]!;
    expect(first.appeal_id).toBe("APL-2027-0001");
    expect(metEverything(memberRow(claimById(first.claim_id)))).toBe(true);
  });

  test("W3-F-5: a units correction lowers the units of its line; the one filed on day 181 still leaves the claim over its limit", () => {
    const corrections = appeals().filter((a) => a.evidence.units_correction !== undefined);
    expect(corrections.length).toBeGreaterThanOrEqual(2);
    for (const a of corrections) {
      const c = claimById(a.claim_id);
      const line = c.item[a.line - 1]!;
      const corrected = Number(a.evidence.units_correction);
      expect(corrected).toBeLessThan(line.quantity.value);
      if (daysBetween(a.decision_date, a.filed_date) === 181) {
        const total = c.item.filter((i) => procOf(i) === procOf(line)).reduce((sum, i) => sum + (i === line ? corrected : i.quantity.value), 0);
        expect(total).toBeGreaterThan(Number(UNIT_LIMITS.find((u) => u.code === procOf(line))!.limit));
      }
    }
  });

  test("W3-F-7: a colon check (Z1211) is billed in person, at place 11 or 19, never by video; the table says so", () => {
    for (const r of SCENARIOS.filter((x) => x.dx_codes!.split("|").includes("Z1211"))) expect(r.pos_codes!.split("|").filter((p) => p === "02" || p === "10")).toEqual([]);
    for (const c of claims.filter((x) => dxCodes(x)[0] === "Z1211")) for (const i of c.item) expect(["11", "19", "22"]).toContain(posOf(i));
  });

  test("W3-F-8: the first diagnosis of every claim that has no planted diagnosis fault is one the scenario table gives each line", () => {
    const planted = new Set(["COD-2", "COD-3", "COD-4", "COD-5"]);
    for (const c of claims.filter((x) => !planted.has(labels.get(x.id)!))) {
      const age = ageAt(dobOf(c), claimDos(c));
      const sex = memberRow(c).sex as string;
      for (const i of c.item) {
        const rows = SCENARIOS.filter((r) => r.procedure_code === procOf(i) && r.dx_codes!.split("|").includes(dxCodes(c)[0]!));
        if (SCENARIOS.every((r) => r.procedure_code !== procOf(i)) || posOf(i) === "98") continue; // ZZ900 (retired) and POS 98 (ADJ-2) have no row by design
        const ok = rows.some((r) => Number(r.min_age) <= age && age <= Number(r.max_age) && (r.sex === "any" || r.sex === sex) && r.pos_codes!.split("|").includes(posOf(i)));
        expect([c.id, procOf(i), dxCodes(c)[0], age, sex, posOf(i), ok]).toEqual([c.id, procOf(i), dxCodes(c)[0], age, sex, posOf(i), true]);
      }
    }
  });

  test("W3-F-9: one provider charges one amount per unit for a code and rate class, and about a fifth of the priced lines are billed under the fee", () => {
    const perUnit = new Map<string, Set<number>>();
    let priced = 0;
    let under = 0;
    for (const c of claims.filter((x) => !["INT-3", "ADJ-2"].includes(labels.get(x.id)!))) {
      for (const i of c.item) {
        const rateClass = POS_CLASS.find((r) => r.pos === posOf(i))?.rate_class;
        const base = feeFor(procOf(i), posOf(i), "2025-10-01");
        if (rateClass === undefined || base === undefined) continue;
        const key = `${billingNpi(c)}|${procOf(i)}|${rateClass}`;
        perUnit.set(key, (perUnit.get(key) ?? new Set()).add(cents(i) / i.quantity.value));
        priced += 1;
        if (cents(i) < feeFor(procOf(i), posOf(i), i.servicedDate)! * i.quantity.value) under += 1;
      }
    }
    expect([...perUnit].filter(([, v]) => v.size > 1).map(([k]) => k)).toEqual([]);
    expect(under / priced).toBeGreaterThan(0.1);
    expect(under / priced).toBeLessThan(0.3);
  });
});

// ---------- determinism, G-3, and the intake shape ----------

describe("determinism and identifiers", () => {
  test("two runs with the same seed give identical bytes (DATA.md:111, BUILD-PLAN 1.4)", () => {
    const a = generate(7);
    const b = generate(7);
    expect(a.code).toBe(0);
    expect(b.code).toBe(0);
    const names = (dir: string) => readdirSync(dir).filter((n) => statSync(join(dir, n)).isFile()).sort();
    expect(names(b.out)).toEqual(names(a.out));
    for (const name of names(a.out)) {
      expect(readFileSync(join(b.out, name)).equals(readFileSync(join(a.out, name)))).toBe(true);
    }
  });

  test("every identifier in the fixtures passes G-3 (acceptance/test_global.py detector)", () => {
    expect(gen.code).toBe(0);
    // The detector is reused, not reimplemented: scan_text() from acceptance/test_global.py runs over the generated
    // directory, not the repository (its own test scans the repository's tracked files and does not see the output).
    const script = `
import json, pathlib, sys
sys.path.insert(0, sys.argv[1])
from test_global import Scan, scan_text
scan = Scan()
files = [p for p in sorted(pathlib.Path(sys.argv[2]).iterdir()) if p.is_file()]
for p in files:
    scan_text(p.name, p.read_text(encoding="utf-8"), scan)
print(json.dumps({
    "files": len(files),
    "findings": [f"{f.where}: {f.value}: {f.rule}" for f in scan.findings],
    "npi": sorted(scan.npi_seen),
    "member": sorted(scan.member_seen),
}))
`;
    const raw = execFileSync("uv", ["run", "python", "-c", script, ACCEPTANCE, gen.out], {
      cwd: REPO,
      encoding: "utf8",
      stdio: ["ignore", "pipe", "pipe"],
    });
    const report = JSON.parse(raw) as { files: number; findings: string[]; npi: string[]; member: string[] };
    expect(report.files).toBe(3);
    expect(report.findings).toEqual([]);
    expect(report.npi).toContain("1900000028");
    expect(report.npi).toContain("1900000036");
    expect(report.member.length).toBeGreaterThan(0);
  });

  test("every claim validates against the intake input shape (contracts/claim-input.schema.json, DATA.md §7.1)", () => {
    const schema = join(CONTRACTS, "claim-input.schema.json");
    expect(existsSync(schema)).toBe(true);
    expect(gen.code).toBe(0);
    const report = schemaReport(schema, join(gen.out, "claims.jsonl"));
    expect(report.lines).toBe(236);
    expect(report.bad).toEqual([]);
  });
});
