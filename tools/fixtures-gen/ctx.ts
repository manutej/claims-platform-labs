// Shared state for building claims: the rng, the tables, the (member, date) pairs already used, and member and
// provider choice. One claim per member per date keeps EDT-1 and EDT-3 (which sum per member and date) clean.
import { ageAt, addDays } from "./dates";
import type { Claim, Line } from "./model";
import { Rng } from "./rng";
import { AUDIT, covered, feeFor, type Member, type Tables } from "./tables";

export interface Ctx { rng: Rng; t: Tables; claims: Claim[]; used: Set<string> }
export interface MemberWish { minAge?: number; exactAge?: number; plan?: string }

export const newCtx = (seed: number, t: Tables): Ctx => ({ rng: new Rng(seed), t, claims: [], used: new Set() });

export function pickMember(ctx: Ctx, dos: string, wish: MemberWish = {}): Member {
  const ok = (m: Member): boolean => {
    const age = ageAt(m.dob, dos);
    return covered(m, dos) && !ctx.used.has(`${m.id}|${dos}`) && (wish.plan === undefined || m.plan === wish.plan)
      && age >= (wish.minAge ?? 0) && (wish.exactAge === undefined || age === wish.exactAge);
  };
  const m = ctx.rng.shuffle(ctx.t.members).find(ok);
  if (m === undefined) throw new Error(`no member for ${dos} ${JSON.stringify(wish)}`);
  ctx.used.add(`${m.id}|${dos}`);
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
  return claim;
}

const LAST_RECEIPT = "2026-12-09";
export function receivedDate(ctx: Ctx, dos: string): string {
  const d = addDays(dos, ctx.rng.int(1, 30));
  return d > LAST_RECEIPT ? LAST_RECEIPT : d;
}
