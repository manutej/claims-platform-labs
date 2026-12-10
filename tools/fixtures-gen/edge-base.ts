// Builder for the 36 edge cases. Each one is an otherwise-clean claim with exactly one thing wrong, so the law that
// refuses it is the only law that does.
import { add, leastUsed, pickMember, pickProvider, priced, useSlot, type Ctx, type MemberWish } from "./ctx";
import { ageAt } from "./dates";
import { dayIn } from "./deal";
import type { Claim, Line } from "./model";
import { billableOn, FY2027_START, type Member } from "./tables";

export interface EdgeOpts {
  dos: string; wish?: MemberWish; member?: Member; dx?: string[]; lines?: Line[]; billing?: string; created?: string;
}

export const BEFORE = ["2025-10-01", "2026-09-30"] as const;
export const AFTER = [FY2027_START, "2026-12-05"] as const;
export const anyDay = (ctx: Ctx): string => dayIn(ctx, BEFORE[0], AFTER[1]);

// A fee-less line (INT-3 and ADJ-2 cases whose code or place has no price): fixed amount, no one's charge.
export const flat = (code: string, cents: number, pos = "11", units = 1): Line => ({ code, mods: [], units, pos, cents, charge: "keep" });

// Office visits that carry I10 and most other adult diagnoses (the scenario table's zz-office rows).
const OFFICE = ["ZZ111", "ZZ200"];

// W3-F-8: the first diagnosis of an edge claim is one the scenario table gives every priced code on it, for this member
// (age and sex), place of service 11 and the release for the date, so a claim's story is true apart from the one fault the
// edge case plants. A code with no scenario row (ZZ900, retired) takes the first diagnosis the other codes allow, or I10.
function carrierDx(ctx: Ctx, lines: Line[], m: Member, dos: string): string {
  const codes = [...new Set(lines.map((l) => l.code))].filter((c) => ctx.sc.codes.includes(c));
  if (codes.length === 0) return "I10";
  const age = ageAt(m.dob, dos);
  const open = ctx.sc.commonDx(codes, age, m.sex).filter((d) => billableOn(ctx.t, d, dos) && codes.every((c) => ctx.sc.allows(c, d, age, m.sex, "11")));
  if (open.length === 0) throw new Error(`fixtures: no diagnosis fits ${codes} for ${m.id} (age ${age}) on ${dos}`);
  return leastUsed(ctx, "d", open);
}

export function edge(ctx: Ctx, label: string, tag: string, o: EdgeOpts): Claim {
  let member = o.member;
  // Data review R1 (F-3, F-8): unless a case needs a particular age, the member is an adult, so I10 or M722 is not on a child.
  if (member === undefined) member = pickMember(ctx, o.dos, o.wish ?? { minAge: 18 });
  else if (!useSlot(ctx, member, o.dos, false)) throw new Error(`${tag}: ${member.id} is not free on ${o.dos}`);
  const lines = o.lines ?? [priced(ctx, ctx.rng.pick(OFFICE), o.dos, "11", 1)];
  return add(ctx, {
    tag, label, member, billing: o.billing ?? pickProvider(ctx, member), dos: o.dos, dx: o.dx ?? [carrierDx(ctx, lines, member, o.dos)],
    lines, created: o.created,
  });
}

export function priceLines(ctx: Ctx, dos: string, specs: [string, number, string[]?][]): Line[] {
  return specs.map(([code, units, mods]) => priced(ctx, code, dos, "11", units, mods ?? []));
}
