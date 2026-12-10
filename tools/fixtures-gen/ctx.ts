// Shared state for building claims: the rng, the tables, the (member, date) pairs already used, and member and
// provider choice. One claim per member per date keeps EDT-1 and EDT-3 (which sum per member and date) clean.
import { ageAt, addDays } from "./dates";
import type { Claim, Line } from "./model";
import { Rng } from "./rng";
import { recordLines } from "./frequency";
import { Scenarios } from "./scenario";
import { AUDIT, covered, feeFor, settled, type Member, type Tables } from "./tables";

// `uses` counts what the clean claims carry so far ("p:" procedure, "d:" first diagnosis, "o:" place of service, "q:" procedure and
// place of service together, W3-F-15), so a draw can take the least used choice and every code, diagnosis and place turns up
// without a lucky seed.
// `charges` is each provider's one charge per unit for a code and rate class ("npi|code|class"), drawn the first time it is needed (W3-F-9).
export interface Ctx {
  rng: Rng; t: Tables; sc: Scenarios; claims: Claim[]; used: Set<string>; uses: Map<string, number>; seen: Set<string>;
  charges: Map<string, number>;
}
export interface MemberWish { minAge?: number; exactAge?: number; plan?: string }

export const newCtx = (seed: number, t: Tables): Ctx =>
  ({ rng: new Rng(seed), t, sc: new Scenarios(t.scenarios), claims: [], used: new Set(), uses: new Map(), seen: new Set(), charges: new Map() });

// The least used of the items (ties broken by the seed); the items must be in a fixed order.
export function leastUsed(ctx: Ctx, kind: "p" | "d" | "o" | "q", items: readonly string[]): string {
  const n = (i: string): number => ctx.uses.get(`${kind}:${i}`) ?? 0;
  const low = Math.min(...items.map(n));
  return ctx.rng.pick(items.filter((i) => n(i) === low));
}

const bump = (ctx: Ctx, key: string): void => void ctx.uses.set(key, (ctx.uses.get(key) ?? 0) + 1);

// A covered member free on dos for whom ok(age) holds; the slot is taken. Undefined when nobody fits. Members who have not met
// the deductible (W3-F-1) are left to `only`, which names one of them; every other draw takes the members who have.
export function findMember(ctx: Ctx, dos: string, ok: (m: Member, age: number) => boolean, only?: Member): Member | undefined {
  const pool = only === undefined ? ctx.t.members.filter((x) => settled(ctx.t, x)) : [only];
  const m = ctx.rng.shuffle(pool).find((x) => covered(x, dos) && !ctx.used.has(`${x.id}|${dos}`) && ok(x, ageAt(x.dob, dos)));
  if (m !== undefined) ctx.used.add(`${m.id}|${dos}`);
  return m;
}

export function pickMember(ctx: Ctx, dos: string, wish: MemberWish = {}): Member {
  const m = findMember(ctx, dos, (x, age) => (wish.plan === undefined || x.plan === wish.plan)
    && age >= (wish.minAge ?? 0) && (wish.exactAge === undefined || age === wish.exactAge));
  if (m === undefined) throw new Error(`no member for ${dos} ${JSON.stringify(wish)}`);
  return m;
}

// Claim a (member, date) slot for a member chosen by the caller. False when it is taken or (needCover) not covered.
export function useSlot(ctx: Ctx, m: Member, dos: string, needCover = true): boolean {
  const key = `${m.id}|${dos}`;
  if (ctx.used.has(key) || (needCover && !covered(m, dos))) return false;
  ctx.used.add(key);
  return true;
}

// A provider outside the audit pair. QF-STANDARD members stay in network (DATA.md 7.8); QF-PLUS may go out.
export function pickProvider(ctx: Ctx, m: Member): string {
  const open = ctx.t.providers.filter((p) => !(AUDIT as readonly string[]).includes(p.npi) && (m.plan !== "QF-STANDARD" || p.network === "in"));
  return ctx.rng.pick(open).npi;
}

export const providersIn = (ctx: Ctx, network: string): string[] =>
  ctx.t.providers.filter((p) => p.network === network && !(AUDIT as readonly string[]).includes(p.npi)).map((p) => p.npi);

// A line at its fee times units. The amount billed is the provider's own charge, which `add` sets when the claim is added
// (W3-F-9); `own` takes a charge that belongs to no provider ("twin|code|class", drawn once) for a line whose amount must
// not depend on the provider: the two audit twins bill the same claims, so they must charge the same.
export function priced(ctx: Ctx, code: string, dos: string, pos: string, units: number, mods: string[] = [], own = false): Line {
  const fee = feeFor(ctx.t, code, pos, dos);
  if (fee === undefined) throw new Error(`no fee for ${code} at ${pos} on ${dos}`);
  if (!own) return { code, mods, units, pos, cents: fee * units };
  const key = `twin|${code}|${ctx.t.posClass.get(pos)}`;
  const charge = ctx.charges.get(key) ?? drawCharge(ctx, feeFor(ctx.t, code, pos, BASE_DATE)!);
  ctx.charges.set(key, charge);
  return { code, mods, units, pos, cents: charge * units, charge: "set" };
}

const BASE_DATE = "2025-10-01"; // the fee every charge is measured against: the first row of every code and class
const drawCharge = (ctx: Ctx, fee: number): number => Math.round((fee * ctx.rng.int(900, 1400)) / 1000);

// W3-F-9: one provider charges the same per unit for the same code and rate class on every claim, 90 to 140 percent of the
// fee, so about a fifth of the lines are billed under the fee and ADJ-2's `min` shows. A line with no fee row is left alone.
export function recharge(ctx: Ctx, npi: string, l: Line): Line {
  const cls = ctx.t.posClass.get(l.pos);
  const fee = feeFor(ctx.t, l.code, l.pos, BASE_DATE);
  if (l.charge === "keep" || cls === undefined || fee === undefined) return l;
  const key = `${npi}|${l.code}|${cls}`;
  if (l.charge === "set") {
    if (!ctx.charges.has(key)) ctx.charges.set(key, l.cents / l.units);
    return l;
  }
  const charge = ctx.charges.get(key) ?? drawCharge(ctx, fee);
  ctx.charges.set(key, charge);
  return { ...l, cents: charge * l.units };
}

export interface Draft {
  tag: string; label: string; member: Member; billing: string; rendering?: string; dos: string; created?: string; dx: string[]; lines: Line[];
}

export function add(ctx: Ctx, d: Draft): Claim {
  const claim: Claim = {
    tag: d.tag, label: d.label, seq: ctx.claims.length, member: d.member.id, dob: d.member.dob, billing: d.billing,
    rendering: d.rendering ?? d.billing, created: d.created ?? receivedDate(ctx, d.dos), dos: d.dos, dx: d.dx, lines: d.lines.map((l) => recharge(ctx, d.billing, l)),
  };
  ctx.claims.push(claim);
  if (d.label === "clean") {
    recordLines(ctx, d.member.id, d.lines.map((l) => l.code));
    bump(ctx, `d:${d.dx[0]}`);
    for (const l of d.lines) { bump(ctx, `p:${l.code}`); bump(ctx, `o:${l.pos}`); bump(ctx, `q:${l.code}|${l.pos}`); }
  }
  return claim;
}

const LAST_RECEIPT = "2026-12-09";
export function receivedDate(ctx: Ctx, dos: string): string {
  const d = addDays(dos, ctx.rng.int(1, 30));
  return d > LAST_RECEIPT ? LAST_RECEIPT : d;
}
