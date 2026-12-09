// Diagnoses that ride along with a clean claim's first diagnosis. The first diagnosis, and every pairing with a procedure,
// comes from the scenario table (DATA.md section 9); this file only adds the second and third codes, and keeps them
// clinically sane: nothing a child cannot have (F-3), nothing a mobility or surgical line cannot sit beside (F-4).
import type { Ctx } from "./ctx";
import type { Claim } from "./model";
import { AUDIT } from "./tables";
import type { Tables } from "./tables";
import { billableOn } from "./tables";

export const EXT = "W010XXA"; // external cause: never first (COD-4)
const PEDIATRIC = ["J069", "J029", "J0190", "H6690", "B349", "R509"];
const ADULT_CHRONIC = ["I10", "E785", "K219", "E039", "G4733", "F329", "E119", "E1165", "G8929", "M5450", "D649", "E538"];
const OLDER_CHRONIC = ["I4891", "J449"]; // from age 40
const TEEN_MISC = ["M2550", "R109", "R5383"];
const NEVER_TOGETHER = [["E119", "E1165"], ["N390", "N3000"]]; // one condition, two codes
const ZERO_SECONDARY = ["Z23", "Z124", "Z1231", "Z125"]; // vaccine and sex-specific screening stand alone
const COMPANIONS = ["Z0000", "Z1211"]; // a wellness or colon visit may list one chronic condition

export const isInjury = (dx: string): boolean => /^S/.test(dx);
export const isHeadOrPoisoning = (dx: string): boolean => /^(S06|S09|T3[6-9]|T[45][0-9]|T6[0-5])/.test(dx);
const isEye = (dx: string): boolean => /^H[0-5][0-9]/.test(dx);

function pool(primary: string, age: number): string[] {
  if (isHeadOrPoisoning(primary) || ZERO_SECONDARY.includes(primary) || isEye(primary)) return [];
  if (age < 12) return PEDIATRIC;
  if (age < 18) return PEDIATRIC.concat(TEEN_MISC);
  return (age >= 40 ? ADULT_CHRONIC.concat(OLDER_CHRONIC) : ADULT_CHRONIC).concat(TEEN_MISC);
}

// Up to three codes after the first, all billable on dos, no repeats, no two codes for one condition.
export function secondaries(ctx: Ctx, primary: string, age: number, dos: string): string[] {
  if (isInjury(primary)) return !isHeadOrPoisoning(primary) && ctx.rng.chance(0.35) ? [EXT] : [];
  const out: string[] = [];
  const want = COMPANIONS.includes(primary) ? ctx.rng.int(0, 1) : ctx.rng.int(0, 2);
  const free = (c: string): boolean => c !== primary && !out.includes(c) && billableOn(ctx.t, c, dos)
    && !NEVER_TOGETHER.some(([a, b]) => [primary, ...out].includes(a!) && c === b || [primary, ...out].includes(b!) && c === a);
  for (let i = 0; i < want; i++) {
    const open = pool(primary, age).filter(free);
    if (open.length > 0) out.push(ctx.rng.pick(open));
  }
  return out;
}

// Every first diagnosis the scenario table can give, plus the external cause: each must turn up on a clean claim.
export const curated = (t: Tables): string[] => [...new Set([...t.scenarios.flatMap((r) => r.dx), EXT])].sort();

// W3-F-3: a claim does not always write its diagnoses as the canonical code. About 30 claims write them dotted (S72.001A), in
// lower case (s72001a) or both, so COD-1 and S-1 have visible work to do. The two claims the contract examples are built from
// are among them, written both ways.
const SHOWN = ["example-hip", "edt3-zz310-b"];
const KINDS = ["dotted", "lower", "both"] as const;
const WRITTEN = 30;

export function written(code: string, kind: (typeof KINDS)[number]): string {
  const dotted = kind !== "lower" && code.length > 3 ? `${code.slice(0, 3)}.${code.slice(3)}` : code;
  return kind === "dotted" ? dotted : dotted.toLowerCase();
}

export function writeRaw(ctx: Ctx): void {
  const show = (c: Claim, kind: (typeof KINDS)[number]): void => { c.raw = c.dx.map((d) => written(d, kind)); };
  for (const c of ctx.claims.filter((x) => SHOWN.includes(x.tag))) show(c, "both");
  // The audit twins stay as they are: they are the same claims twice, and each is written once, canonically (AUD-1).
  const audit = (c: Claim): boolean => (AUDIT as readonly string[]).includes(c.billing);
  const pool = ctx.rng.shuffle(ctx.claims.filter((c) => c.label === "clean" && !SHOWN.includes(c.tag) && !audit(c)));
  let n = SHOWN.length;
  for (const c of pool) {
    if (n >= WRITTEN) break;
    const kind = KINDS[n % KINDS.length]!;
    if (c.dx.every((d) => written(d, kind) === d)) continue; // nothing to show: try the next claim
    show(c, kind);
    n++;
  }
  // An INT-2 duplicate is an exact copy of its original, so it writes the diagnoses the same way.
  for (const dup of ctx.claims.filter((c) => c.tag.startsWith("dup-"))) dup.raw = ctx.claims.find((c) => `dup-${c.tag}` === dup.tag)?.raw;
}
