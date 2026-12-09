// Once-per-member services (data review R2-2). Wellness visits, screenings and prostate tests are billed at most once per
// member in the fixture period, which is shorter than the 365 days a repeat would need, so "once" is the whole rule.
// It also keeps a first wellness visit before any yearly one. Clean claims only; edge cases are exempt.
import type { Ctx } from "./ctx";

const FIXED: Record<string, string> = {
  G0438: "wellness", G0439: "wellness", G0102: "prostate", G0103: "prostate", G0008: "flu", G0009: "pneumococcal", V2020: "frames", G0121: "screening", G0101: "screening", Q0091: "screening",
};

export function groupOf(ctx: Ctx, code: string): string | undefined {
  if (FIXED[code] !== undefined) return FIXED[code];
  return ctx.t.scenarios.some((r) => r.code === code && r.id === "zz-screening") ? "screening" : undefined;
}

// True when the member has not had the code's group yet and no line already chosen for this claim is in the group.
export function onceOk(ctx: Ctx, memberId: string, code: string, chosen: readonly string[]): boolean {
  const g = groupOf(ctx, code);
  return oneAidOk(code, chosen) && (g === undefined || (!ctx.seen.has(`${memberId}|${g}`) && !chosen.some((c) => groupOf(ctx, c) === g)));
}

// Walking aids: one per claim (a person walks on one aid at a time), but each may be bought again by another claim.
const AIDS = ["E0100", "E0105", "E0114"];
export const oneAidOk = (code: string, chosen: readonly string[]): boolean => !AIDS.includes(code) || !chosen.some((c) => AIDS.includes(c));

export function recordLines(ctx: Ctx, memberId: string, codes: readonly string[]): void {
  for (const c of codes) {
    const g = groupOf(ctx, c);
    if (g !== undefined) ctx.seen.add(`${memberId}|${g}`);
  }
}
