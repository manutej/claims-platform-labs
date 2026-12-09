// Guards for the coverage rules that hold by construction but depend on the deck draws. A seed that breaks one fails
// loudly here instead of writing a file that the data review would have to catch.
import type { Ctx } from "./ctx";
import { CURATED, EXT } from "./dx";

function need(ok: boolean, what: string): void {
  if (!ok) throw new Error(`fixtures: ${what}`);
}

export function selfCheck(ctx: Ctx): void {
  const clean = ctx.claims.filter((c) => c.label === "clean");
  const edge = ctx.claims.length - clean.length;
  need(clean.length === 200 && edge === 36, `expected 200 clean and 36 edge, got ${clean.length} and ${edge}`);
  const dx = new Set(clean.flatMap((c) => c.dx));
  need(dx.size >= 40 && dx.size <= 60 && CURATED.every((c) => dx.has(c)), `diagnosis coverage: ${dx.size} distinct, missing ${CURATED.filter((c) => !dx.has(c))}`);
  const used = new Set(clean.flatMap((c) => c.lines.map((l) => l.code)));
  need(ctx.t.feeCodes.every((c) => used.has(c)) && used.size === ctx.t.feeCodes.length, `procedure coverage: ${ctx.t.feeCodes.filter((c) => !used.has(c))} unused`);
  need(clean.filter((c) => c.dx.some((d) => d.length === 7)).length >= 30, "fewer than 30 claims with a 7-character code");
  need(clean.filter((c) => c.dx.some((d) => d.includes("X"))).length >= 8 && dx.has(EXT), "fewer than 8 claims with a placeholder X");
  const pos = new Set(clean.flatMap((c) => c.lines.map((l) => l.pos)));
  need(["10", "02", "22"].every((p) => pos.has(p)), "POS 10, 02 and 22 are not all used");
}
