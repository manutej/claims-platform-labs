// The structural built-in positives of DATA.md section 4 and 7.8: RT/LT pairs, the audit twins, half-cent claims, and the
// pair, bypass and unit-limit positives. 30 clean claims in all. Each is one clean claim passing every law.
import { add, pickMember, pickProvider, priced, providersIn, useSlot, type Ctx } from "./ctx";
import { dayIn } from "./deal";
import type { DxPicker } from "./dx";
import type { Line } from "./model";
import { AUDIT, feeFor, FY2027_START } from "./tables";

const BEFORE = ["2025-10-01", "2026-09-30"] as const;
const AFTER = [FY2027_START, "2026-12-05"] as const;
const side = (ctx: Ctx, i: number): string => {
  const [from, to] = i % 2 === 0 ? BEFORE : AFTER;
  return dayIn(ctx, from, to);
};

// Four pairs of one-line claims, same member, rendering NPI, date, code, units and amount; RT on one, LT on the other.
function rtLtPairs(ctx: Ctx): void {
  ["ZZ120", "L1830", "ZZ130", "ZZ140"].forEach((code, i) => {
    const dos = side(ctx, i);
    const member = pickMember(ctx, dos, { minAge: 18 });
    const billing = pickProvider(ctx, member);
    const line = priced(ctx, code, dos, "11", 1);
    for (const mod of ["RT", "LT"]) add(ctx, { tag: `${mod}${i}`, label: "clean", member, billing, dos, dx: ["M2550"], lines: [{ ...line, mods: [mod] }] });
  });
}

// Six claims, each billed twice: by the seeded provider (XS on its column-two line) and by its twin (XS on the first only).
function auditTwins(ctx: Ctx, picker: DxPicker): void {
  const orphans = ctx.rng.shuffle(["ZZ121", "ZZ131", "ZZ141", "ZZ151", "ZZ220", "ZZ221", "ZZ300", "ZZ301"]).slice(0, 6);
  const extras = ["A4206", "A4253", "E0100", "E0105", "J1815", "V2020", "J2270"];
  orphans.forEach((orphan, i) => {
    const dos = side(ctx, i);
    const member = pickMember(ctx, dos, { minAge: 18 });
    const codes = [orphan, ...ctx.rng.shuffle(extras).slice(0, ctx.rng.int(0, 1))];
    const lines = codes.map((c) => priced(ctx, c, dos, "11", 1));
    const dx = picker.pick("GEN", dos, codes, []);
    AUDIT.forEach((npi, k) => {
      const xs = k === 0 || i === 0;
      const out: Line[] = lines.map((l) => (l.code === orphan && xs ? { ...l, mods: ["XS"] } : l));
      add(ctx, { tag: `aud${k}-${i}`, label: "clean", member, billing: npi, dos, dx, lines: out });
    });
  });
}

// Six one-line claims: QF-STANDARD member past the 100000 deductible, out-of-network provider, allowed cents = 10 mod 20,
// so that 3500 bps of the allowed amount lands on a half cent (DATA.md 7.8, G-2).
const HALF_DX: Record<string, string> = { J1100: "J449", J3420: "E538", E0100: "M2550", A4253: "E119", E0105: "M2550", A4206: "E1165" };
function halfCents(ctx: Ctx): void {
  const members = ctx.t.members.filter((m) => m.plan === "QF-STANDARD" && m.met >= 100_000);
  const out = providersIn(ctx, "out");
  for (let i = 0; i < 6; i++) {
    const member = members[i % members.length]!;
    let dos = side(ctx, i);
    while (!useSlot(ctx, member, dos)) dos = side(ctx, i);
    const code = Object.keys(HALF_DX)[i]!;
    const fee = feeFor(ctx.t, code, "11", dos)!;
    const k = ctx.rng.int(Math.ceil((0.65 * fee - 10) / 20), Math.floor((fee - 10) / 20));
    const line: Line = { code, mods: [], units: 1, pos: "11", cents: 20 * k + 10 };
    add(ctx, { tag: `half${i}`, label: "clean", member, billing: out[i % out.length]!, dos, dx: [HALF_DX[code]!], lines: [line] });
  }
}

function twoLine(ctx: Ctx, picker: DxPicker, tag: string, codes: [string, string], mods: [string[], string[]], dos: string): void {
  const member = pickMember(ctx, dos, { minAge: 18 });
  const lines = codes.map((c, i) => priced(ctx, c, dos, "11", 1, mods[i]));
  add(ctx, { tag, label: "clean", member, billing: pickProvider(ctx, member), dos, dx: picker.pick("GEN", dos, codes, []), lines });
}

// A deleted pair billed after its deletion, a legitimate bypass, XU where no pair is active, and units exactly at a limit.
function pairPositives(ctx: Ctx, picker: DxPicker): void {
  twoLine(ctx, picker, "deleted-pair", ["ZZ130", "ZZ131"], [[], []], dayIn(ctx, "2026-07-15", "2026-09-30"));
  twoLine(ctx, picker, "bypass", ["ZZ140", "ZZ141"], [[], ["XS"]], dayIn(ctx, ...BEFORE));
  twoLine(ctx, picker, "xu-clean", ["ZZ150", "ZZ151"], [[], ["XU"]], dayIn(ctx, "2025-10-02", "2026-09-30"));
  const dos = dayIn(ctx, ...AFTER);
  const member = pickMember(ctx, dos, { minAge: 18 });
  const lines = [priced(ctx, "ZZ310", dos, "11", 2), priced(ctx, "ZZ310", dos, "11", 4)]; // 2 + 4 = the limit of 6
  add(ctx, { tag: "at-limit", label: "clean", member, billing: pickProvider(ctx, member), dos, dx: picker.pick("GEN", dos, ["ZZ310"], []), lines });
}

export function structuralClean(ctx: Ctx, picker: DxPicker): void {
  rtLtPairs(ctx);
  auditTwins(ctx, picker);
  halfCents(ctx);
  pairPositives(ctx, picker);
}
