// Edge cases refused by the plan's own laws (EDT-1 to EDT-3, ADJ-1, ADJ-2, ADJ-4): 15 claims.
import { addDays, addOneYear } from "./dates";
import type { Ctx } from "./ctx";
import { dayIn } from "./deal";
import { AFTER, BEFORE, edge, flat, priceLines } from "./edge-base";

const AUDIT_UNITS_PROVIDER = "1900000028"; // the three ZZ310 claims go to the audit provider, never to a provider outside the pair
const OLDER = { minAge: 50 }; // the scenario table gives the diagnostic ZZ codes and the screening rows' shared diagnoses from 45 or 50

function bundles(ctx: Ctx): void {
  for (const [a, b] of [["ZZ140", "ZZ141"], ["ZZ100", "ZZ101"], ["ZZ200", "ZZ201"]] as const) {
    const dos = dayIn(ctx, ...BEFORE);
    edge(ctx, "EDT-1", `edt1-${a}`, { dos, wish: OLDER, lines: priceLines(ctx, dos, [[a, 1], [b, 1]]) }); // column two denied, no modifier
  }
  const dos = dayIn(ctx, ...BEFORE);
  edge(ctx, "EDT-2", "edt2-xs", { dos, wish: OLDER, lines: priceLines(ctx, dos, [["ZZ120", 1], ["ZZ121", 1, ["XS"]]]) }); // indicator 0
  const first = "2025-10-01"; // the one day ZZ150 and ZZ151 are active; indicator 9 grants nothing
  edge(ctx, "EDT-2", "edt2-xu", { dos: first, wish: OLDER, lines: priceLines(ctx, first, [["ZZ150", 1], ["ZZ151", 1, ["XU"]]]) });
}

function limits(ctx: Ctx): void {
  const zz310 = (tag: string, units: number[]): void => {
    const dos = dayIn(ctx, ...AFTER);
    const lines = priceLines(ctx, dos, units.map((u) => ["ZZ310", u] as [string, number]));
    edge(ctx, "EDT-3", tag, { dos, wish: OLDER, lines, billing: AUDIT_UNITS_PROVIDER });
  };
  zz310("edt3-zz310-a", [8]);
  zz310("edt3-zz310-b", [4, 3]);
  zz310("edt3-zz310-c", [4, 4, 4]);
  const retired = dayIn(ctx, "2026-01-05", "2026-08-30"); // ZZ900 is active until 2026-09-30, limit 0
  edge(ctx, "EDT-3", "edt3-zz900", { dos: retired, lines: [flat("ZZ900", 9000)] });
  const dos = dayIn(ctx, ...BEFORE);
  edge(ctx, "EDT-3", "edt3-ind1", { dos, wish: OLDER, lines: priceLines(ctx, dos, [["ZZ103", 6], ["ZZ132", 1]]) }); // 6 over 4; 1 under 2
}

function adjudication(ctx: Ctx): void {
  const late = "2025-10-20";
  edge(ctx, "ADJ-1", "adj1-late", { dos: late, created: addDays(addOneYear(late), 1) });
  const old = "2025-11-03";
  edge(ctx, "ADJ-1", "adj1-400", { dos: old, created: addDays(old, 400) });
  const dos = dayIn(ctx, ...BEFORE);
  edge(ctx, "ADJ-2", "adj2-pos98", { dos, lines: [flat("ZZ111", 14700, "98")] }); // 98 has no price
  const byId = (id: string) => ctx.t.members.find((m) => m.id === id)!;
  const died = ctx.t.members.find((m) => m.death !== null)!;
  const ended = ctx.t.members.find((m) => m.end !== null)!;
  edge(ctx, "ADJ-4", "adj4-death", { dos: addDays(died.death!, 38), member: byId(died.id) });
  edge(ctx, "ADJ-4", "adj4-end", { dos: addDays(ended.end!, 44), member: byId(ended.id) });
}

export function planEdges(ctx: Ctx): void {
  bundles(ctx);
  limits(ctx);
  adjudication(ctx);
}
