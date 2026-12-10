// Builds the lines and diagnoses of one random clean claim from the scenario table (DATA.md section 9). The first line's
// procedure is the least used so far, so all 55 fee-schedule codes turn up; every other choice is a row of the table.
import { addDays } from "./dates";
import { findMember, leastUsed, priced, type Ctx } from "./ctx";
import { secondaries } from "./dx";
import { onceOk } from "./frequency";
import type { Line } from "./model";
import type { Member } from "./tables";
import { billableOn, pairsWith } from "./tables";
import { ageAt } from "./dates";

const WALKING_AIDS = ["E0100", "E0105", "E0114"]; // lower-limb diagnoses only, so no second diagnosis rides along (R2-1)
const NEVER_TOGETHER = [["G0438", "G0439"]]; // an initial and a subsequent wellness visit on one day make no sense

export interface Content { member: Member; dx: string[]; lines: Line[] }

// Most units a code may carry on one line: vaccines, screenings, equipment and the like are billed once.
function maxUnits(code: string): number {
  if (code.startsWith("ZZ") || code === "A4253" || code === "A4206") return 3;
  return code.startsWith("J") ? 2 : 1;
}

function fits(ctx: Ctx, code: string, have: readonly string[]): boolean {
  const clash = NEVER_TOGETHER.some(([a, b]) => (code === a && have.includes(b!)) || (code === b && have.includes(a!)));
  return !have.includes(code) && !clash && !pairsWith(ctx.t, code, have);
}

function unitsFor(ctx: Ctx, code: string): number {
  if (ctx.t.scenarios.some((r) => r.code === code && (r.id === "zz-office" || r.id === "zz-screening"))) return 1; // R3-5
  const u = Math.min(ctx.rng.pick([1, 1, 1, 1, 2, 2, 3]), maxUnits(code));
  const limit = ctx.t.limits.get(code)?.limit;
  return limit === undefined ? u : Math.max(1, Math.min(u, limit));
}

// Extra lines for the same diagnosis, member and place of service: only codes the table allows there.
function extraCodes(ctx: Ctx, codes: string[], dx: string, m: Member, age: number, pos: string): string[] {
  const out = [...codes];
  for (let i = ctx.rng.pick([0, 0, 0, 0, 1, 1, 1, 2]); i > 0; i--) {
    const open = ctx.sc.codes.filter((c) => fits(ctx, c, out) && onceOk(ctx, m.id, c, out) && ctx.sc.allows(c, dx, age, m.sex, pos));
    if (open.length > 0) out.push(leastUsed(ctx, "p", open));
  }
  return out;
}

// Content for the first procedure on a date of service, or undefined when no member fits (the caller tries another day).
// `only` names a member who has not met the deductible (W3-F-1); without it the member is one who has.
export function dealClaim(ctx: Ctx, first: string, dos: string, forcedDx?: string, only?: Member): Content | undefined {
  const member = findMember(ctx, dos, (m, age) => onceOk(ctx, m.id, first, []) && ctx.sc.dxOptions(first, age, m.sex).some((d) => billableOn(ctx.t, d, dos) && (forcedDx === undefined || d === forcedDx)), only);
  if (member === undefined) return undefined;
  const age = ageAt(member.dob, dos);
  const options = ctx.sc.dxOptions(first, age, member.sex).filter((d) => billableOn(ctx.t, d, dos) && (forcedDx === undefined || d === forcedDx));
  const primary = leastUsed(ctx, "d", options);
  // The place is the one this procedure has used least, so a service that may be in person or by video turns up both ways (W3-F-15).
  const pos = leastUsed(ctx, "q", ctx.sc.posOptions(first, primary, age, member.sex).map((p) => `${first}|${p}`)).split("|")[1]!;
  const codes = extraCodes(ctx, [first], primary, member, age, pos);
  const lines = codes.map((code) => priced(ctx, code, dos, pos, unitsFor(ctx, code)));
  return { member, dx: [primary, ...(codes.some((c) => WALKING_AIDS.includes(c)) ? [] : secondaries(ctx, primary, age, dos))], lines };
}

export const dayIn = (ctx: Ctx, from: string, to: string): string => {
  const span = (Date.parse(`${to}T00:00:00Z`) - Date.parse(`${from}T00:00:00Z`)) / 86_400_000;
  return addDays(from, ctx.rng.int(0, span));
};
