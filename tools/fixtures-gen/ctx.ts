// Shared state for building claims: the rng, the tables, the (member, date) pairs already used, and member and
// provider choice. One claim per member per date keeps EDT-1 and EDT-3 (which sum per member and date) clean.
import { ageAt, addDays } from "./dates";
import type { Claim, Line } from "./model";
import { Rng } from "./rng";
import { recordLines } from "./frequency";
import { Scenarios } from "./scenario";
import { AUDIT, covered, feeFor, type Member, type Tables } from "./tables";

// `uses` counts what the clean claims carry so far ("p:" procedure, "d:" first diagnosis, "o:" place of service), so a
// draw can take the least used choice and every code, diagnosis and place turns up without a lucky seed.
export interface Ctx { rng: Rng; t: Tables; sc: Scenarios; claims: Claim[]; used: Set<string>; uses: Map<string, number>; seen: Set<string> }
export interface MemberWish { minAge?: number; exactAge?: number; plan?: string }

export const newCtx = (seed: number, t: Tables): Ctx =>
  ({ rng: new Rng(seed), t, sc: new Scenarios(t.scenarios), claims: [], used: new Set(), uses: new Map(), seen: new Set() });

// The least used of the items (ties broken by the seed); the items must be in a fixed order.
export function leastUsed(ctx: Ctx, kind: "p" | "d" | "o", items: readonly string[]): string {
  const n = (i: string): number => ctx.uses.get(`${kind}:${i}`) ?? 0;
  const low = Math.min(...items.map(n));
  return ctx.rng.pick(items.filter((i) => n(i) === low));
}

const bump = (ctx: Ctx, key: string): void => void ctx.uses.set(key, (ctx.uses.get(key) ?? 0) + 1);

// A covered member free on dos for whom ok(age) holds; the slot is taken. Undefined when nobody fits.
export function findMember(ctx: Ctx, dos: string, ok: (m: Member, age: number) => boolean): Member | undefined {
  const m = ctx.rng.shuffle(ctx.t.members).find((x) => covered(x, dos) && !ctx.used.has(`${x.id}|${dos}`) && ok(x, ageAt(x.dob, dos)));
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

// A line priced inside the realism band: billed is 65 to 135 percent of fee times units (DATA.md 7.7 allows 60 to 140).
export function priced(ctx: Ctx, code: string, dos: string, pos: string, units: number, mods: string[] = []): Line {
  const fee = feeFor(ctx.t, code, pos, dos);
  if (fee === undefined) throw new Error(`no fee for ${code} at ${pos} on ${dos}`);
  return { code, mods, units, pos, cents: Math.round((fee * units * ctx.rng.int(650, 1350)) / 1000) };
}

export interface Draft {
  tag: string; label: string; member: Member; billing: string; rendering?: string; dos: string; created?: string; dx: string[]; lines: Line[];
}

export function add(ctx: Ctx, d: Draft): Claim {
  const claim: Claim = {
    tag: d.tag, label: d.label, seq: ctx.claims.length, member: d.member.id, dob: d.member.dob, billing: d.billing,
    rendering: d.rendering ?? d.billing, created: d.created ?? receivedDate(ctx, d.dos), dos: d.dos, dx: d.dx, lines: d.lines,
  };
  ctx.claims.push(claim);
  if (d.label === "clean") {
    recordLines(ctx, d.member.id, d.lines.map((l) => l.code));
    bump(ctx, `d:${d.dx[0]}`);
    for (const l of d.lines) { bump(ctx, `p:${l.code}`); bump(ctx, `o:${l.pos}`); }
  }
  return claim;
}

const LAST_RECEIPT = "2026-12-09";
export function receivedDate(ctx: Ctx, dos: string): string {
  const d = addDays(dos, ctx.rng.int(1, 30));
  return d > LAST_RECEIPT ? LAST_RECEIPT : d;
}
