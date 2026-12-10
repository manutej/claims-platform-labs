// The structural built-in positives of DATA.md section 4 and 7.8: RT/LT pairs, the audit twins, half-cent claims, and the
// pair, bypass and unit-limit positives. 31 clean claims in all. Each is one clean claim passing every law.
import { add, leastUsed, pickMember, pickProvider, priced, providersIn, recharge, useSlot, type Ctx } from "./ctx";
import { ageAt } from "./dates";
import { dayIn, dealClaim } from "./deal";
import type { Line } from "./model";
import { AUDIT, billableOn, feeFor, FY2027_START, settled, type Member } from "./tables";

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
    const lines = codes.map((c) => priced(ctx, c, dos, "11", 1, [], true)); // one amount for both twins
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
    const line: Line = { code, mods: [], units: 1, pos: "11", cents: 20 * k + 10, charge: "set" };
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
// coinsurance is 3700 and the plan pays 14800, the ADJ-3 Yes example). Data review R1, F-1. Its dates are fixed, so the
// examples keep their values when the generator changes; only the claim number moves.
function exampleHip(ctx: Ctx): void {
  const member = ctx.t.members.find((m) => m.met >= 50_000 && m.plan === "QF-STANDARD" && ageAt(m.dob, AFTER[0]) >= 90)!;
  const dos = "2026-11-11";
  if (!useSlot(ctx, member, dos)) throw new Error(`fixtures: ${member.id} is not free on ${dos}`);
  const line: Line = { code: "ZZ120", mods: ["RT"], units: 1, pos: "11", cents: 18500, charge: "set" };
  const billing = ctx.t.providers.find((p) => p.network === "in" && !(AUDIT as readonly string[]).includes(p.npi))!.npi;
  add(ctx, { tag: "example-hip", label: "clean", member, billing, dos, created: "2026-11-12", dx: ["S72001A"], lines: [line] });
}

// W3-F-1: the members who have not met their deductible get the only claims they have, in network, one of each kind. Where
// the deductible left is small (25000 or less) one claim allows more than that, so a learner sees the deductible, the
// coinsurance and a plan payment on one claim. Where it is large, two claims allow less than that between them: ADJ-3 starts
// every claim from the same amount left (R-22), so a second claim that also took the full amount would charge it twice.
const left = (ctx: Ctx, m: Member, network: string): number => Math.max(0, (ctx.t.deductibles.get(`${m.plan}|${network}`) ?? 0) - m.met);
const allowedTotal = (ctx: Ctx, dos: string, lines: Line[]): number =>
  lines.reduce((sum, l) => sum + Math.min(l.cents, (feeFor(ctx.t, l.code, l.pos, dos) ?? 0) * l.units), 0);

function deductibleClaims(ctx: Ctx): void {
  const unmet = ctx.t.members.filter((m) => !settled(ctx.t, m));
  unmet.forEach((member, k) => {
    // The network with the least deductible left (but some): the smallest amount a learner can see used up.
    const nets = (member.plan === "QF-PLUS" ? ["in", "out"] : ["in"]).filter((n) => left(ctx, member, n) > 0);
    const network = nets.sort((a, b) => left(ctx, member, a) - left(ctx, member, b))[0]!;
    const rest = left(ctx, member, network);
    const wanted = rest <= 25_000 ? 1 : 2;
    let spent = 0;
    for (let n = 0; n < wanted; n++) {
      for (let tries = 0; ; tries++) {
        if (tries > 600) throw new Error(`fixtures: no claim for ${member.id}, ${rest} left in network`);
        const dos = side(ctx, k + n);
        const age = ageAt(member.dob, dos);
        const open = ctx.sc.codes.filter((c) => ctx.sc.dxOptions(c, age, member.sex).length > 0);
        const content = dealClaim(ctx, leastUsed(ctx, "p", open), dos, undefined, member);
        if (content === undefined) continue;
        const billing = ctx.rng.pick(providersIn(ctx, network));
        const allowed = allowedTotal(ctx, dos, content.lines.map((l) => recharge(ctx, billing, l)));
        const fits = wanted === 1 ? allowed > rest : spent + allowed <= rest && allowed <= rest / 2;
        if (!fits) { ctx.used.delete(`${member.id}|${dos}`); continue; }
        spent += allowed;
        add(ctx, { tag: `ded-${member.id}-${n}`, label: "clean", member, billing, dos, dx: content.dx, lines: content.lines });
        break;
      }
    }
  });
}

export function structuralClean(ctx: Ctx): void {
  exampleHip(ctx);
  rtLtPairs(ctx);
  auditTwins(ctx);
  halfCents(ctx);
  pairPositives(ctx);
  deductibleClaims(ctx);
}
