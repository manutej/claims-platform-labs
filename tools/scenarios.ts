// The scenario table of DATA.md section 9 (data review R1, F-2 to F-5, F-9): which procedure goes with which diagnoses,
// ages, sex and places of service. Build-side only. gen-plan.ts writes it to data/plan/scenarios.csv and the fixture
// generator reads that file back, so a clean claim line can only be one the table allows.
// Codes are HCPCS Level II (vendored in data/hcpcs), the fictional ZZnnn procedures and ICD-10-CM (data/icd10cm).

export interface ZzCode { code: string; category: string }

type Sex = "F" | "M" | "any";
const ANY_AGE: [number, number] = [0, 120];

const PEDIATRIC = ["J069", "J029", "J0190", "H6690", "B349", "R509"];
const INFECTION = ["N390", "L03115"];
const ADULT_CHRONIC = ["I10", "E785", "K219", "E039", "G4733", "F329", "E119", "E1165", "G8929", "M5450", "D649", "E538"];
const OLDER_CHRONIC = ["I4891", "J449"]; // atrial fibrillation and COPD: from age 40
const ADULT_MISC = ["M2550", "R5383", "R071", "R109", "J189"];
const FRACTURE = ["S52501A", "S82101A", "S42001A", "S62101A"];
const LIMB_INJURY = [...FRACTURE, "S8010XA", "S93401A", "S6000XA", "S8990XA", "S9031XA", "S7001XA"];
const HEAD_OR_POISON = ["S0990XA", "S060X0A", "T360X1A", "T391X1A"];
const DIABETES = ["E119", "E1165"];

export interface Row { id: string; code: string; dx: string[]; min: number; max: number; sex: Sex; pos: string[] }

const row = (id: string, code: string, dx: string[], [min, max]: [number, number], sex: Sex, pos: string): Row =>
  ({ id, code, dx, min, max, sex, pos: pos.split("|") });

// The Level II scenarios, one short story each. Ages are whole years on the date of service.
function levelTwo(): Row[] {
  return [
    row("flu-shot", "G0008", ["Z23"], [1, 120], "any", "11|12|19"),
    row("pneumonia-shot", "G0009", ["Z23"], [19, 120], "any", "11|12|19"),
    row("wellness-first-visit", "G0438", ["Z0000"], [65, 120], "any", "11|12|10|02"),
    row("wellness-yearly-visit", "G0439", ["Z0000"], [65, 120], "any", "11|12|10|02"),
    row("pelvic-breast-exam", "G0101", ["Z124", "Z1231"], [21, 120], "F", "11|19"),
    row("pap-smear-collection", "Q0091", ["Z124"], [21, 120], "F", "11|19"),
    row("prostate-exam", "G0102", ["Z125"], [50, 120], "M", "11|19"),
    row("psa-blood-test", "G0103", ["Z125"], [50, 120], "M", "11|19"),
    row("colon-screening", "G0121", ["Z1211"], [45, 120], "any", "11|19|22"),
    row("antibiotic-shot", "J0696", ["N390", "J189", "L03115"], [1, 120], "any", "11|12|21|22|23"),
    row("antibiotic-shot", "J0120", ["J189", "L03115"], [18, 120], "any", "11|22|23"),
    row("urinary-tray", "A4310", ["N390", "N3000"], [18, 120], "any", "11|12|21|22|23"),
    row("b12-shot", "J3420", ["E538", "D649"], [18, 120], "any", "11|12|19"),
    row("steroid-shot", "J1100", ["J449"], [40, 120], "any", "11|12|22|23"),
    row("steroid-shot", "J1100", ["J0190", "J029"], [2, 120], "any", "11|12|22|23"),
    row("eyeglass-frames", "V2020", ["H5213", "H5203"], [6, 120], "any", "11"),
    row("eyeglass-frames", "V2020", ["H524"], [40, 120], "any", "11"),
    row("diabetes-supplies", "A4253", DIABETES, [18, 120], "any", "11|12"),
    row("diabetes-supplies", "A4206", DIABETES, [18, 120], "any", "11|12"),
    row("insulin-shot", "J1815", DIABETES, [18, 120], "any", "11|12"),
    row("crutches", "E0114", LIMB_INJURY, [8, 120], "any", "11|12|19"),
    row("walking-cane", "E0100", ["M2550", "M5450", "S8990XA", "S93401A", "S7001XA"], [18, 120], "any", "11|12|19"),
    row("walking-cane", "E0105", ["M2550", "M5450", "S8990XA", "S93401A", "S7001XA"], [18, 120], "any", "11|12|19"),
    row("knee-immobilizer", "L1830", ["S8010XA", "S82101A", "S8990XA", "M2550"], [12, 120], "any", "11|12|19"),
    row("surgical-tray", "A4550", FRACTURE, [5, 120], "any", "11|19|22|23"),
    row("fracture-pain-shot", "J2270", FRACTURE, [18, 120], "any", "21|22|23"),
    row("fracture-pain-shot", "J2270", ["S72001A"], [50, 120], "any", "21|22|23"),
    row("portable-xray", "Q0092", [...FRACTURE, "S0990XA", "S060X0A"], ANY_AGE, "any", "12|21|22"),
    row("portable-xray", "Q0092", ["S72001A"], [50, 120], "any", "12|21|22"),
  ];
}

interface Band { dx: string[]; age: [number, number]; pos: string }
// One band list per fictional category: the same story for every ZZ code of that category.
const ZZ_BANDS: Record<string, Band[]> = {
  "office procedure": [
    { dx: [...PEDIATRIC, ...INFECTION], age: [0, 17], pos: "11|12|10|02|19|22" },
    { dx: [...ADULT_CHRONIC, ...ADULT_MISC, ...INFECTION], age: [18, 120], pos: "11|12|10|02|19|22" },
    { dx: OLDER_CHRONIC, age: [40, 120], pos: "11|12|10|02|19|22" },
  ],
  "minor procedure": [
    { dx: ["L03115", "M2550", ...LIMB_INJURY, "S0990XA", "S060X0A"], age: ANY_AGE, pos: "11|12|19|22|23" },
  ],
  "diagnostic service": [
    { dx: [...PEDIATRIC, ...INFECTION, ...LIMB_INJURY, ...HEAD_OR_POISON], age: [0, 17], pos: "11|19|21|22|23" },
    { dx: [...ADULT_CHRONIC, ...ADULT_MISC, ...INFECTION, ...LIMB_INJURY, ...HEAD_OR_POISON], age: [18, 120], pos: "11|19|21|22|23" },
    { dx: ["S72001A", ...OLDER_CHRONIC], age: [50, 120], pos: "11|19|21|22|23" },
  ],
  "therapy service": [
    { dx: LIMB_INJURY, age: [5, 17], pos: "11|12|19|22" },
    { dx: ["M2550", "M5450", "M722", "M7221", "G8929", "F329", "R5383", ...LIMB_INJURY], age: [18, 120], pos: "11|12|19|22" },
  ],
  "screening service": [
    { dx: ["Z0000", "I10", "E785", "E039", "F329", "E119"], age: [18, 120], pos: "11|10|02|19" },
    { dx: ["Z1211"], age: [45, 120], pos: "11|10|02|19" },
  ],
};

function fictional(zz: ZzCode[]): Row[] {
  return zz.flatMap(({ code, category }) =>
    (ZZ_BANDS[category] ?? []).map((b) => row(`zz-${category.split(" ")[0]}`, code, b.dx, b.age, "any", b.pos)));
}

export const SCENARIO_HEADER = ["scenario_id", "procedure_code", "dx_codes", "min_age", "max_age", "sex", "pos_codes"];

export function scenarioRows(zz: ZzCode[]): string[][] {
  return [...levelTwo(), ...fictional(zz)].map((r) =>
    [r.id, r.code, r.dx.join("|"), String(r.min), String(r.max), r.sex, r.pos.join("|")]);
}
