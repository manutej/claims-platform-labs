// RED tests for cell 1.4: tools/gen-fixtures.ts (spec/DATA.md section 4). Written before the generator exists.
//
// Contract under test:
//   bun tools/gen-fixtures.ts --seed <n> --out <dir>
//   writes <dir>/claims.jsonl (236 lines), <dir>/labels.jsonl (one line per claim), <dir>/appeals.jsonl (12 lines).
//   Output is deterministic from the seed (same seed, same bytes).
//
// Every test that reads output first asserts the generator exited 0 and the file exists, so a missing generator
// fails as an assertion (exit code 1 where 0 was expected), not as a module error.
//
// Assumptions the owner has not yet confirmed (listed as ASK in tests/data/RED-RUN-1.2b-1.4.md):
//   A1. claims.jsonl lines use the FHIR-R4 subset of spec/ARCHITECTURE.md ("Input shape", lines 47-53): resourceType,
//       id, created (received date), contained[Patient] (identifier[0].value = member ID, birthDate), provider and
//       careTeam[0] (NPIs), diagnosis[] (coding[0].code), item[] (servicedDate, productOrService, modifier[],
//       quantity.value, net.value as decimal text, locationCodeableConcept).
//   A2. labels.jsonl lines are {"claim_id": ..., "case": ...} with case "clean" or a law ID such as "INT-1".
//   A3. appeals.jsonl lines carry "appeal_id".
//   A4. The intake input schema is not named anywhere in contracts/ (see the ASK test at the end).
//
// Oracle: the counts and required cases written in DATA.md section 4 and the laws in spec/ONTOLOGY.md it cites.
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
const SEED = 1;
const FY2027_START = "2026-10-01"; // DATA.md:83 and section 4: the FY2027 release is in force from this date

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

// ---------- shapes (assumption A1, A2, A3) ----------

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

function loadLabels(gen: Gen): Map<string, string> {
  const rows = loadJsonl(gen, "labels.jsonl") as { claim_id: string; case: string }[];
  return new Map(rows.map((r) => [r.claim_id, r.case]));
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
const dxCodes = (c: Claim): string[] => c.diagnosis.map((d) => d.diagnosisCodeableConcept.coding[0]!.code);
const procOf = (i: Item): string => i.productOrService.coding[0]!.code;
const modsOf = (i: Item): string[] => (i.modifier ?? []).map((m) => m.coding[0]!.code).sort();
const posOf = (i: Item): string => i.locationCodeableConcept.coding[0]!.code;
const claimDos = (c: Claim): string => c.item[0]!.servicedDate;
const cents = (i: Item): number => Math.round(Number(i.net.value) * 100);

// ---------- reference tables (read from the vendored plan and ICD files; the generator's output is not used) ----------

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
const MEMBERS = jsonlFile("members.jsonl");
const BYPASS = new Set(csvRows("bypass_modifiers.csv").map((r) => r.modifier!));
const AUDIT_NPIS = new Set(["1900000028", "1900000036"]); // DATA.md section 3 (providers) and AUD-1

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
    labels = loadLabels(gen);
    clean = claims.filter((c) => labels.get(c.id) === "clean");
  } else {
    claims = [];
    labels = new Map();
    clean = [];
  }
});

const edge = (law: string): Claim[] => claims.filter((c) => labels.get(c.id) === law);

// ---------- counts and files ----------

describe("counts and files (DATA.md section 4)", () => {
  test("claims.jsonl has 236 claims (DATA.md:112)", () => {
    expect(loadJsonl(gen, "claims.jsonl").length).toBe(236);
  });

  test("labels.jsonl has exactly one label per claim (DATA.md:146)", () => {
    const rows = loadJsonl(gen, "labels.jsonl") as { claim_id: string }[];
    expect(rows.length).toBe(236);
    expect(new Set(rows.map((r) => r.claim_id)).size).toBe(236);
  });

  // ASK (not asserted): DATA.md:112 says 200 clean and 36 edge. The EDT-2 "XU" row passes (DATA.md:136), so it is
  // not one of "one row per refusal a law names" (DATA.md:124). Under that reading the split is 201 / 35 or the XU
  // claim is clean; the count is ambiguous, so neither reading is asserted.

  test("appeals.jsonl has 12 appeals with one repeated appeal ID (DATA.md:149)", () => {
    const appeals = loadJsonl(gen, "appeals.jsonl") as { appeal_id: string }[];
    expect(appeals.length).toBe(12);
    const counts = new Map<string, number>();
    for (const a of appeals) counts.set(a.appeal_id, (counts.get(a.appeal_id) ?? 0) + 1);
    expect([...counts.values()].filter((n) => n > 1).length).toBe(1);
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

  test("Diagnoses: at least 6 claims use a code that exists in only one release, M722 before and M7221 after (DATA.md:119)", () => {
    // ASK: the row says "used on the right side of 2026-10-01" but its examples include M722 before the boundary.
    // Asserted on the examples only.
    const single = clean.filter((c) => {
      const dos = claimDos(c);
      return dos < FY2027_START ? dxCodes(c).includes("M722") : dxCodes(c).includes("M7221");
    });
    expect(single.length).toBeGreaterThanOrEqual(6);
  });

  test("Procedures: 1 to 3 lines, the eleven named HCPCS codes present, and ZZ codes used (DATA.md:120)", () => {
    for (const c of clean) {
      expect(c.item.length).toBeGreaterThanOrEqual(1);
      expect(c.item.length).toBeLessThanOrEqual(3);
    }
    const named = ["G0008", "G0009", "G0438", "G0439", "G0101", "Q0091", "J0696", "J1100", "J3420", "A4253", "E0114"];
    const used = new Set(clean.flatMap((c) => c.item.map(procOf)));
    for (const code of named) expect(used.has(code)).toBe(true);
    // ASK (not asserted): "about 25" HCPCS and "about 30" ZZ codes; no tolerance is stated.
    expect([...used].some((code) => code.startsWith("ZZ"))).toBe(true);
  });

  test("Realism: billed amounts 60 to 140 percent of the fee for the line's rate class (DATA.md:121)", () => {
    // ASK: per unit (fee * units) or per line (fee)? Asserted per unit, the reading that fee_schedule.csv implies.
    const classByPos = new Map(POS_CLASS.map((r) => [r.pos!, r.rate_class!]));
    for (const c of clean) {
      for (const item of c.item) {
        const rateClass = classByPos.get(posOf(item));
        expect(rateClass).toBeDefined();
        const dos = item.servicedDate;
        const fee = FEES.filter((f) => f.code === procOf(item) && f.rate_class === rateClass && f.effective_date! <= dos)
          .sort((a, b) => (a.effective_date! < b.effective_date! ? 1 : -1))[0];
        expect(fee).toBeDefined();
        const ratio = cents(item) / (Number(fee!.fee_cents) * item.quantity.value);
        expect(ratio).toBeGreaterThanOrEqual(0.6);
        expect(ratio).toBeLessThanOrEqual(1.4);
      }
    }
    // ASK (not asserted): "an injection code with an infection diagnosis" and "a preventive visit code with Z0000":
    // no injection or preventive procedure is named. Z0000 is asserted on the diagnosis side only.
    expect(clean.some((c) => dxCodes(c).includes("Z0000"))).toBe(true);
  });

  test("Built-in positives: at least four legitimate RT and LT pairs (INT-2 yes case) (DATA.md:122)", () => {
    // ASK: whether a pair is two lines on one claim or two claims. Asserted as a lower bound that both readings meet.
    const pairs = new Set<string>();
    for (const c of clean) {
      for (const a of c.item) {
        for (const b of c.item) {
          if (a === b || procOf(a) !== procOf(b) || a.servicedDate !== b.servicedDate) continue;
          if (modsOf(a).includes("RT") && modsOf(b).includes("LT")) pairs.add(`${c.id}:${a.sequence}:${b.sequence}`);
        }
      }
    }
    expect(pairs.size).toBeGreaterThanOrEqual(4);
  });

  test("Built-in positives: exactly 12 clean claims from the two audit providers (DATA.md:122, AUD-1)", () => {
    expect(clean.filter((c) => AUDIT_NPIS.has(billingNpi(c)) || AUDIT_NPIS.has(renderingNpi(c))).length).toBe(12);
  });

  test("Built-in positives: exactly 3 clean claims received on the anniversary of the date of service (DATA.md:122, ADJ-1)", () => {
    expect(clean.filter((c) => c.created === addOneYear(claimDos(c))).length).toBe(3);
  });

  test("Built-in positives: at least 6 lines with 3500 bps coinsurance on a half-cent amount (DATA.md:122, G-2)", () => {
    // ASK: which amount (billed or allowed) and whether "at least" or "exactly" 6. Asserted as a lower bound.
    expect(BENEFITS.some((b) => b.coinsurance_bps === "3500")).toBe(true);
    const halfCent = clean.flatMap((c) => c.item).filter((i) => (cents(i) * 3500) % 10_000 === 5_000);
    expect(halfCent.length).toBeGreaterThanOrEqual(6);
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
        if (codes.has(p.column1!) && codes.has(p.column2!) && p.effective_date! <= claimDos(c)) {
          if (p.deletion_date === "" || claimDos(c) <= p.deletion_date!) denied.add(`${p.column1}>${p.column2}`);
        }
      }
    }
    expect(denied.size).toBe(3);
  });

  test("EDT-2 (2): XS on an indicator-0 pair is denied (DATA.md:136)", () => {
    // ASK (not asserted): the second row, XU on an indicator-9 pair after its deletion date, is a pass (DATA.md:136),
    // so it is not a refusal and the count of 2 conflicts with "one row per refusal" (DATA.md:124) and ONTOLOGY EDT-2.
    const rows = edge("EDT-2");
    expect(rows.some((c) => c.item.some((i) => modsOf(i).includes("XS")) && PTP.some((p) => p.modifier_indicator === "0"))).toBe(true);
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
    const member = (c: Claim) => MEMBERS.find((m) => m.member_id === memberOf(c))!;
    expect(rows.some((c) => member(c).date_of_death !== null && claimDos(c) > member(c).date_of_death!)).toBe(true);
    expect(rows.some((c) => member(c).coverage_end !== null && claimDos(c) > member(c).coverage_end!)).toBe(true);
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
    });
    const report = JSON.parse(raw) as { files: number; findings: string[]; npi: string[]; member: string[] };
    expect(report.files).toBeGreaterThanOrEqual(3);
    expect(report.findings).toEqual([]);
    expect(report.npi).toContain("1900000028");
    expect(report.npi).toContain("1900000036");
    expect(report.member.length).toBeGreaterThan(0);
  });

  test("every claim validates against the intake input shape", () => {
    // ASK, not asserted: no intake-INPUT JSON Schema exists in contracts/. claim.schema.json is titled "intake output
    // (CON-1, CON-3)" and requires claim_id and schema_version, which an input does not have. ARCHITECTURE.md:47-53
    // describes the input as a FHIR subset with no schema file. Until the owner names the schema, this test cannot
    // reach a validation step; it fails here on purpose.
    const namedSchema: string | null = null;
    expect(namedSchema).toBe("contracts/<intake-input>.schema.json (ASK: owner to name it)");
  });
});
