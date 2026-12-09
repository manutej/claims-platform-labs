// The scenario table of DATA.md section 9 (data review R1, F-2 to F-5, F-9): which procedure goes with which diagnoses,
// ages, sex and places of service. Build-side only. gen-plan.ts writes it to data/plan/scenarios.csv and the fixture
// generator reads that file back, so a clean claim line can only be one the table allows.
// Codes are HCPCS Level II (vendored in data/hcpcs), the fictional ZZnnn procedures and ICD-10-CM (data/icd10cm).

export interface ZzCode { code: string; category: string }

type Sex = "F" | "M" | "any";
const ANY_AGE: [number, number] = [0, 120];

const FRACTURE = ["S52501A", "S82101A", "S42001A", "S62101A"];
const LOWER_LIMB_INJURY = ["S82101A", "S8010XA", "S93401A", "S8990XA", "S9031XA", "S7001XA"]; // walking aids: lower limb only
const KNEE_HIP_ARTHRITIS = ["M1711", "M1712", "M170", "M1611", "M1612"];
const DIABETES = ["E119", "E1165"];

export interface Row { id: string; code: string; dx: string[]; min: number; max: number; sex: Sex; pos: string[] }

const row = (id: string, code: string, dx: string[], [min, max]: [number, number], sex: Sex, pos: string): Row =>
  ({ id, code, dx, min, max, sex, pos: pos.split("|") });

// The Level II scenarios, one short story each (the sentence is in STORIES). Ages are whole years on the date of service.
function levelTwo(): Row[] {
  const aid = (id: string, code: string): Row[] => [
    row(id, code, LOWER_LIMB_INJURY, [18, 120], "any", "11|12|19"),
    row(id, code, KNEE_HIP_ARTHRITIS, [50, 120], "any", "11|12|19"),
  ];
  return [
    row("flu-shot", "G0008", ["Z23"], [1, 120], "any", "11|12|19"),
    row("pneumonia-shot", "G0009", ["Z23"], [50, 120], "any", "11|12|19"),
    row("wellness-first-visit", "G0438", ["Z0000"], [65, 120], "any", "11|12|10|02"),
    row("wellness-yearly-visit", "G0439", ["Z0000"], [66, 120], "any", "11|12|10|02"),
    row("pelvic-breast-exam", "G0101", ["Z124"], [21, 120], "F", "11|19"),
    row("pap-smear-collection", "Q0091", ["Z124"], [21, 120], "F", "11|19"),
    row("prostate-exam", "G0102", ["Z125"], [50, 120], "M", "11|19"),
    row("psa-blood-test", "G0103", ["Z125"], [50, 120], "M", "11|19"),
    row("colon-screening", "G0121", ["Z1211"], [45, 85], "any", "22|19"),
    row("antibiotic-shot", "J0696", ["N390", "J189", "L03115"], [1, 120], "any", "11|12|22|23"),
    row("antibiotic-shot", "J0120", ["J189", "L03115"], [18, 120], "any", "11|22|23"),
    row("urinary-tray", "A4310", ["R339"], [18, 120], "any", "11|12|22|23"),
    row("b12-shot", "J3420", ["E538", "D519"], [18, 120], "any", "11|12|19"),
    row("steroid-shot", "J1100", ["J449", "J0190", "J029"], [40, 120], "any", "11|12|22|23"),
    row("eyeglass-frames", "V2020", ["H5213", "H5203"], [6, 120], "any", "11"),
    row("eyeglass-frames", "V2020", ["H524"], [40, 120], "any", "11"),
    row("diabetes-supplies", "A4253", DIABETES, [18, 120], "any", "11|12"),
    row("diabetes-supplies", "A4206", DIABETES, [18, 120], "any", "11|12"),
    row("insulin-shot", "J1815", DIABETES, [18, 120], "any", "11|12"),
    row("crutches", "E0114", LOWER_LIMB_INJURY, [8, 120], "any", "11|12|19"),
    ...aid("walking-cane", "E0100"),
    ...aid("walking-cane", "E0105"),
    row("knee-immobilizer", "L1830", ["S8010XA", "S82101A", "S8990XA", "M2550"], [12, 120], "any", "11|12|19"),
    row("surgical-tray", "A4550", FRACTURE, [5, 120], "any", "11|19|22|23"),
    row("fracture-pain-shot", "J2270", FRACTURE, [18, 120], "any", "22|23"),
    row("portable-xray", "Q0092", [...FRACTURE, "S72001A"], [50, 120], "any", "12"),
  ];
}

interface Band { dx: string[]; age: [number, number]; pos: string }
// One band list per fictional category: the same story for every ZZ code of that category. Eight diagnoses at most.
const ZZ_BANDS: Record<string, Band[]> = {
  "office procedure": [
    { dx: ["J069", "J029", "J0190", "H6690", "B349", "R509", "N390", "L03115"], age: [0, 17], pos: "11|12|10|02|19|22" },
    { dx: ["I10", "E785", "K219", "E039", "E119", "M2550", "Z0000", "N390"], age: [18, 120], pos: "11|12|10|02|19|22" },
  ],
  "minor procedure": [
    { dx: ["L03115", "M2550", "S8010XA", "S93401A", "S6000XA", "S9031XA", "S52501A", "S0990XA"], age: ANY_AGE, pos: "11|12|19|22|23" },
  ],
  "diagnostic service": [
    { dx: ["T360X1A", "T391X1A", "S060X0A", "S82101A", "R109", "J189"], age: ANY_AGE, pos: "11|19|21|22|23" },
    { dx: ["S72001A", "I4891", "J449", "R071", "R5383", "E1165", "M2550", "I10"], age: [50, 120], pos: "11|19|21|22|23" },
  ],
  "therapy service": [
    { dx: ["M2550", "M5450", "M722", "M7221", "G8929", "S93401A", "S8010XA", "S8990XA"], age: [18, 120], pos: "11|12|19|22" },
  ],
  // W3-F-7: a checkup may be by video (10) or at another telehealth place (02); a colon check is a procedure, in person only.
  "screening service": [
    { dx: ["Z0000"], age: [45, 120], pos: "11|10|02|19" },
    { dx: ["Z1211"], age: [45, 120], pos: "11|19" },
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

// One plain sentence per scenario id, so a learner reads the story without a code lookup (data review R2, LOAD).
export const STORIES: [string, string][] = [
  ["flu-shot", "Flu shot given at the office, at home or at a hospital outpatient clinic, for anyone from age 1; the visit reason is the shot itself"],
  ["pneumonia-shot", "Pneumonia vaccine at the office, at home or at a hospital outpatient clinic, from age 50"],
  ["wellness-first-visit", "A person 65 or older has a first yearly wellness visit, in person or by video, once"],
  ["wellness-yearly-visit", "A person 66 or older has a later yearly wellness visit, in person or by video"],
  ["pelvic-breast-exam", "A woman from age 21 has a screening pelvic and breast exam"],
  ["pap-smear-collection", "A woman from age 21 has a pap smear sample taken"],
  ["prostate-exam", "A man from age 50 has a prostate cancer exam"],
  ["psa-blood-test", "A man from age 50 has a prostate blood test"],
  ["colon-screening", "A person aged 45 to 85 has a screening colonoscopy at a hospital outpatient department"],
  ["antibiotic-shot", "An antibiotic shot for a urinary, lung or skin infection, at the office, at home or in a hospital"],
  ["urinary-tray", "An adult who cannot empty the bladder gets a catheter insertion tray"],
  ["b12-shot", "An adult with low B12 or B12 anemia gets a vitamin B12 shot"],
  ["steroid-shot", "A steroid shot from age 40 for a lung flare-up, sinus infection or sore throat"],
  ["eyeglass-frames", "Eyeglass frames bought at an office or shop for nearsightedness, farsightedness or, from 40, reading vision"],
  ["diabetes-supplies", "An adult with type 2 diabetes gets glucose test strips or syringes"],
  ["insulin-shot", "An adult with type 2 diabetes gets an insulin injection"],
  ["crutches", "A pair of crutches from age 8 for an injured knee, leg, ankle or foot"],
  ["walking-cane", "A cane for an adult with a leg injury, or from age 50 with hip or knee arthritis"],
  ["knee-immobilizer", "A knee brace from age 12 for a knee, leg or ankle injury or joint pain"],
  ["surgical-tray", "A sterile tray used to treat a broken bone"],
  ["fracture-pain-shot", "An adult with a broken bone gets a morphine shot in the emergency room or hospital outpatient department"],
  ["portable-xray", "A mobile x-ray crew comes to the home of a person 50 or older with a broken bone"],
  ["zz-office", "A fictional office visit: children with colds and infections, adults with common long-term conditions"],
  ["zz-minor", "A fictional minor procedure for a skin infection, joint pain or a small injury"],
  ["zz-diagnostic", "A fictional test: poisoning, concussion or leg fracture at any age, chest and heart problems from 50"],
  ["zz-therapy", "A fictional therapy session for an adult with joint, back or foot pain or a minor injury"],
  ["zz-screening", "A fictional screening for a person 45 or older: a checkup, in person or by video, or a colon check, in person only"],
  ["zz-retired", "A fictional service the plan retired on 2026-09-30: its unit limit is zero, so every unit billed is over it"],
];
