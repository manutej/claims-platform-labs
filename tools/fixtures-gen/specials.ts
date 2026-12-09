// The structural built-in positives of DATA.md section 4 and 7.8: RT/LT pairs, the audit twins, half-cent claims, and the
// pair, bypass and unit-limit positives. 31 clean claims in all. Each is one clean claim passing every law.
import { add, leastUsed, pickMember, pickProvider, priced, providersIn, useSlot, type Ctx } from "./ctx";
import { ageAt } from "./dates";
import { dayIn } from "./deal";
import type { Line } from "./model";
import { AUDIT, billableOn, feeFor, FY2027_START, type Member } from "./tables";

const BEFORE = ["2025-10-01", "2026-09-30"] as const;
const AFTER = [FY2027_START, "2026-12-05"] as const;
const side = (ctx: Ctx, i: number): string => {
  const [from, to] = i % 2 === 0 ? BEFORE : AFTER;
  return dayIn(ctx, from, to);
};

// A first diagnosis that every code allows for this member on this date, drawn least-used first.
function commonDx(ctx: Ctx, codes: readonly string[], m: Member, dos: string): string | undefined {
  const open = ctx.sc.commonDx(codes, ageAt(m.dob, dos), m.sex).filter((d) => billableOn(ctx.t, d, dos));
  return open.length === 0 ? undefined : leastUsed(ctx, "d", open);
}

function needDx(ctx: Ctx, codes: readonly string[], m: Member, dos: string): string {
  const dx = commonDx(ctx, codes, m, dos);
  if (dx === undefined) throw new Error(`fixtures: no diagnosis fits ${codes} for ${m.id} on ${dos}`);
  return dx;
}

// Four pairs of one-line claims, same member, rendering NPI, date, code, units and amount; RT on one, LT on the other.
function rtLtPairs(ctx: Ctx): void {
  ["ZZ120", "L1830", "ZZ130", "ZZ132"].forEach((code, i) => {
    const dos = side(ctx, i);
    const member = pickMember(ctx, dos, { minAge: 50 });
    const billing = pickProvider(ctx, member);
    const line = priced(ctx, code, dos, "11", 1);
    for (const mod of ["RT", "LT"]) add(ctx, { tag: `${mod}${i}`, label: "clean", member, billing, dos, dx: ["M2550"], lines: [{ ...line, mods: [mod] }] }); // a limb: every code above allows M2550
  });
}

// Six claims, each billed twice: by the seeded provider (XS on its column-two line) and by its twin (XS on the first only).
function auditTwins(ctx: Ctx): void {
  const orphans = ctx.rng.shuffle(["ZZ121", "ZZ131", "ZZ141", "ZZ151", "ZZ220", "ZZ221", "ZZ300"]).slice(0, 6);
  const extras = ["A4206", "A4253", "E0100", "E0105", "J1815", "V2020"];
  orphans.forEach((orphan, i) => {
    const dos = side(ctx, i);
    const member = pickMember(ctx, dos, { minAge: 50 });
    const extra = ctx.rng.chance(0.5) ? ctx.rng.shuffle(extras).find((e) => commonDx(ctx, [orphan, e], member, dos) !== undefined) : undefined;
    const codes = extra === undefined ? [orphan] : [orphan, extra];
    const lines = codes.map((c) => priced(ctx, c, dos, "11", 1));
    const dx = [needDx(ctx, codes, member, dos)];
    AUDIT.forEach((npi, k) => {
      const xs = k === 0 || i === 0;
      const out: Line[] = lines.map((l) => (l.code === orphan && xs ? { ...l, mods: ["XS"] } : l));
      add(ctx, { tag: `aud${k}-${i}`, label: "clean", member, billing: npi, dos, dx, lines: out });
    });
  });
}

// Six one-line claims: QF-STANDARD member past the 100000 deductible, out-of-network provider, allowed cents = 10 mod 20,
// so that 3500 bps of the allowed amount lands on a half cent (DATA.md 7.8, G-2).
const HALF_DX: Record<string, string> = { J0696: "J189", J3420: "E538", E0100: "S93401A", A4253: "E119", E0105: "S8990XA", A4206: "E1165" };
function halfCents(ctx: Ctx): void {
  const members = ctx.t.members.filter((m) => m.plan === "QF-STANDARD" && m.met >= 100_000);
  const out = providersIn(ctx, "out");
  for (let i = 0; i < 6; i++) {
    const code = Object.keys(HALF_DX)[i]!;
    let dos = side(ctx, i);
    let member = members[i % members.length]!;
    // Any deductible-met member the scenario table allows (age) for this code, on a day that member is free.
    for (let n = 0; n < 500; n++) {
      const fit = members.filter((m) => ctx.sc.allows(code, HALF_DX[code]!, ageAt(m.dob, dos), m.sex, "11"));
      member = ctx.rng.pick(fit.length > 0 ? fit : members);
      if (useSlot(ctx, member, dos)) break;
      dos = side(ctx, i);
    }
    const fee = feeFor(ctx.t, code, "11", dos)!;
    const k = ctx.rng.int(Math.ceil((0.65 * fee - 10) / 20), Math.floor((fee - 10) / 20));
    const line: Line = { code, mods: [], units: 1, pos: "11", cents: 20 * k + 10 };
    add(ctx, { tag: `half${i}`, label: "clean", member, billing: out[i % out.length]!, dos, dx: [HALF_DX[code]!], lines: [line] });
  }
}

function twoLine(ctx: Ctx, tag: string, codes: [string, string], mods: [string[], string[]], dos: string): void {
  const member = pickMember(ctx, dos, { minAge: 50 });
  const lines = codes.map((c, i) => priced(ctx, c, dos, "11", 1, mods[i]));
  add(ctx, { tag, label: "clean", member, billing: pickProvider(ctx, member), dos, dx: [needDx(ctx, codes, member, dos)], lines });
}

// A deleted pair billed after its deletion, a legitimate bypass, XU where no pair is active, and units exactly at a limit.
function pairPositives(ctx: Ctx): void {
  twoLine(ctx, "deleted-pair", ["ZZ130", "ZZ131"], [[], []], dayIn(ctx, "2026-07-15", "2026-09-30"));
  twoLine(ctx, "bypass", ["ZZ140", "ZZ141"], [[], ["XS"]], dayIn(ctx, ...BEFORE));
  twoLine(ctx, "xu-clean", ["ZZ150", "ZZ151"], [[], ["XU"]], dayIn(ctx, "2025-10-02", "2026-09-30"));
  const dos = dayIn(ctx, ...AFTER);
  const member = pickMember(ctx, dos, { minAge: 50 });
  const lines = [priced(ctx, "ZZ310", dos, "11", 2), priced(ctx, "ZZ310", dos, "11", 4)]; // 2 + 4 = the limit of 6
  add(ctx, { tag: "at-limit", label: "clean", member, billing: pickProvider(ctx, member), dos, dx: [needDx(ctx, ["ZZ310"], member, dos)], lines });
}

// The one claim the contract examples (contracts/examples, acceptance/fixtures/contract) are built from: a 90-year-old with
// a right hip fracture, one right-side line at exactly the 18500 ZZ120 fee, the deductible already met (so 2000 bps
// coinsurance is 3700 and the plan pays 14800, the ADJ-3 Yes example). Data review R1, F-1.
function exampleHip(ctx: Ctx): void {
  const member = ctx.t.members.find((m) => m.met >= 50_000 && m.plan === "QF-STANDARD" && ageAt(m.dob, AFTER[0]) >= 90)!;
  let dos = dayIn(ctx, ...AFTER);
  while (!useSlot(ctx, member, dos)) dos = dayIn(ctx, ...AFTER);
  const line: Line = { code: "ZZ120", mods: ["RT"], units: 1, pos: "11", cents: 18500 };
  const billing = ctx.t.providers.find((p) => p.network === "in" && !(AUDIT as readonly string[]).includes(p.npi))!.npi;
  add(ctx, { tag: "example-hip", label: "clean", member, billing, dos, dx: ["S72001A"], lines: [line] });
}

export function structuralClean(ctx: Ctx): void {
  exampleHip(ctx);
  rtLtPairs(ctx);
  auditTwins(ctx);
  halfCents(ctx);
  pairPositives(ctx);
}
