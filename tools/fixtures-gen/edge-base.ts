// Builder for the 36 edge cases. Each one is an otherwise-clean claim with exactly one thing wrong, so the law that
// refuses it is the only law that does.
import { add, pickMember, pickProvider, priced, useSlot, type Ctx, type MemberWish } from "./ctx";
import { dayIn } from "./deal";
import type { Claim, Line } from "./model";
import { FY2027_START, type Member } from "./tables";

export interface EdgeOpts {
  dos: string; wish?: MemberWish; member?: Member; dx?: string[]; lines?: Line[]; billing?: string; created?: string;
}

export const BEFORE = ["2025-10-01", "2026-09-30"] as const;
export const AFTER = [FY2027_START, "2026-12-05"] as const;
export const anyDay = (ctx: Ctx): string => dayIn(ctx, BEFORE[0], AFTER[1]);

// A fee-less line (INT-3 and ADJ-2 cases whose code or place has no price): fixed amount.
export const flat = (code: string, cents: number, pos = "11", units = 1): Line => ({ code, mods: [], units, pos, cents });

export function edge(ctx: Ctx, label: string, tag: string, o: EdgeOpts): Claim {
  let member = o.member;
  // Data review R1 (F-3, F-8): unless a case needs a particular age, the member is an adult, so I10 or M722 is not on a child.
  if (member === undefined) member = pickMember(ctx, o.dos, o.wish ?? { minAge: 18 });
  else if (!useSlot(ctx, member, o.dos, false)) throw new Error(`${tag}: ${member.id} is not free on ${o.dos}`);
  const code = ctx.rng.pick(["ZZ111", "ZZ200", "ZZ210", "ZZ202"]);
  return add(ctx, {
    tag, label, member, billing: o.billing ?? pickProvider(ctx, member), dos: o.dos, dx: o.dx ?? ["I10"],
    lines: o.lines ?? [priced(ctx, code, o.dos, "11", 1)], created: o.created,
  });
}

export function priceLines(ctx: Ctx, dos: string, specs: [string, number, string[]?][]): Line[] {
  return specs.map(([code, units, mods]) => priced(ctx, code, dos, "11", units, mods ?? []));
}
