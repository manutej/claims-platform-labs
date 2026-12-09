// The 170 random clean claims: one plan entry each (side of 2026-10-01, forced M722 or M7221, anniversary receipt).
import { addOneYear } from "./dates";
import { add, leastUsed, pickProvider, receivedDate, type Ctx } from "./ctx";
import { dayIn, dealClaim, type Content } from "./deal";
import { curated, EXT } from "./dx";
import type { Plan } from "./schedule";
import { billableOn, FY2027_START } from "./tables";

const WINDOWS = {
  before: ["2025-10-01", "2026-09-30"], after: [FY2027_START, "2026-12-05"], anniv: ["2025-10-01", "2025-12-04"],
} as const;
const DAY_TRIES = 200;

// A diagnosis the clean claims have not carried yet and that is billable on dos, so every curated code turns up
// whatever the seed (the rarest ones need a child, or a woman over 20, on a lucky day otherwise).
function unusedDx(ctx: Ctx, dos: string): string | undefined {
  const open = curated(ctx.t).filter((d) => d !== EXT && !ctx.uses.has(`d:${d}`) && billableOn(ctx.t, d, dos));
  return open.length === 0 ? undefined : ctx.rng.pick(open);
}

// The first procedure is the least used among those whose scenario rows can carry the wanted diagnosis; any ZZ code
// for an anniversary claim.
function candidates(ctx: Ctx, plan: Plan, want: string | undefined): string[] {
  const rows = ctx.t.scenarios.filter((r) => want === undefined || r.dx.includes(want));
  const codes = [...new Set(rows.map((r) => r.code))].sort();
  return plan.anniv ? codes.filter((c) => c.startsWith("ZZ")) : codes;
}

function deal(ctx: Ctx, plan: Plan): { dos: string; content: Content } {
  const [from, to] = WINDOWS[plan.anniv ? "anniv" : plan.after ? "after" : "before"];
  const tried = new Set<string>();
  for (let i = 0; i < DAY_TRIES; i++) {
    const dos = dayIn(ctx, from, to);
    const want = plan.forced ?? (plan.anniv ? undefined : unusedDx(ctx, dos));
    // The least used procedure that has not just failed to find a member: a once-only service can run out of members.
    const open = candidates(ctx, plan, want).filter((c) => !tried.has(c));
    const first = leastUsed(ctx, "p", open.length > 0 ? open : candidates(ctx, plan, want));
    const content = dealClaim(ctx, first, dos, want);
    if (content !== undefined) return { dos, content };
    tried.add(first);
  }
  throw new Error(`fixtures: no claim fits ${JSON.stringify(plan)}`);
}

export function randomClaims(ctx: Ctx, plans: Plan[]): void {
  plans.forEach((plan, i) => {
    const { dos, content } = deal(ctx, plan);
    add(ctx, {
      tag: `r${i}`, label: "clean", member: content.member, billing: pickProvider(ctx, content.member), dos, dx: content.dx,
      lines: content.lines, created: plan.anniv ? addOneYear(dos) : receivedDate(ctx, dos),
    });
  });
}
