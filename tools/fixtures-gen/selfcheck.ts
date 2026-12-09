// Guards for the coverage rules that hold by construction but depend on the deck draws. A seed that breaks one fails
// loudly here instead of writing a file that the data review would have to catch.
import type { Ctx } from "./ctx";
import { ageAt } from "./dates";
import { curated, EXT } from "./dx";
import { feeFor, settled } from "./tables";

function need(ok: boolean, what: string): void {
  if (!ok) throw new Error(`fixtures: ${what}`);
}

export function selfCheck(ctx: Ctx): void {
  const clean = ctx.claims.filter((c) => c.label === "clean");
  const edge = ctx.claims.length - clean.length;
  need(clean.length === 200 && edge === 36, `expected 200 clean and 36 edge, got ${clean.length} and ${edge}`);
  const dx = new Set(clean.flatMap((c) => c.dx));
  const want = curated(ctx.t);
  need(dx.size >= 40 && dx.size <= 60 && want.every((c) => dx.has(c)), `diagnosis coverage: ${dx.size} distinct, missing ${want.filter((c) => !dx.has(c))}`);
  const used = new Set(clean.flatMap((c) => c.lines.map((l) => l.code)));
  need(ctx.t.feeCodes.every((c) => used.has(c)) && used.size === ctx.t.feeCodes.length, `procedure coverage: ${ctx.t.feeCodes.filter((c) => !used.has(c))} unused`);
  need(clean.filter((c) => c.dx.some((d) => d.length === 7)).length >= 30, "fewer than 30 claims with a 7-character code");
  need(clean.filter((c) => c.dx.some((d) => d.includes("X"))).length >= 8 && dx.has(EXT), "fewer than 8 claims with a placeholder X");
  const pos = new Set(clean.flatMap((c) => c.lines.map((l) => l.pos)));
  need(["10", "02", "22"].every((p) => pos.has(p)), "POS 10, 02 and 22 are not all used");
  deductibleCheck(ctx);
  chargeCheck(ctx);
}

// W3-F-1: a member who has not met the deductible has one or two claims in all, and the others have as many as they like.
function deductibleCheck(ctx: Ctx): void {
  for (const m of ctx.t.members.filter((x) => !settled(ctx.t, x))) {
    const n = ctx.claims.filter((c) => c.member === m.id).length;
    need(n >= 1 && n <= 2, `${m.id} has not met the deductible and has ${n} claims; it should have one or two`);
  }
}

// W3-F-9: one provider charges the same amount per unit for one code and rate class on every line that has a fee.
function chargeCheck(ctx: Ctx): void {
  const seen = new Map<string, number>();
  for (const c of ctx.claims) {
    for (const l of c.lines) {
      const cls = ctx.t.posClass.get(l.pos);
      if (l.charge === "keep" || cls === undefined || feeFor(ctx.t, l.code, l.pos, "2025-10-01") === undefined) continue;
      const key = `${c.billing}|${l.code}|${cls}`;
      const per = l.cents / l.units;
      need(Number.isInteger(per) && (seen.get(key) ?? per) === per, `${c.tag}: ${key} is billed at ${per} a unit, not ${seen.get(key)}`);
      seen.set(key, per);
    }
  }
}

// Data review R1 (F-2 to F-5): every clean line is a row of the scenario table for the member's age and sex.
export function scenarioCheck(ctx: Ctx): void {
  for (const c of ctx.claims.filter((x) => x.label === "clean")) {
    const m = ctx.t.members.find((x) => x.id === c.member)!;
    const age = ageAt(m.dob, c.dos);
    for (const l of c.lines) need(ctx.sc.allows(l.code, c.dx[0]!, age, m.sex, l.pos), `${c.tag}: ${l.code} with ${c.dx[0]} at age ${age} sex ${m.sex} POS ${l.pos} is not in scenarios.csv`);
  }
}
