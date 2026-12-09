// Which kind of claim each random slot is, which side of 2026-10-01 it falls on, and which slots must carry M722 or M7221.
import type { Kind } from "./dx";
import type { Plan } from "./random";
import type { Rng } from "./rng";

const KIND_COUNTS: [Kind, number][] = [["PREV", 34], ["DIAB", 18], ["INJ", 45], ["INF", 38], ["GEN", 35]];
export const RANDOM_TOTAL = KIND_COUNTS.reduce((s, [, n]) => s + n, 0);
const FORCED_EACH = 4; // DATA.md 7.9 asks for at least 3 on each side

export function shuffleKinds(rng: Rng, nAfter: number): Plan[] {
  const kinds = rng.shuffle(KIND_COUNTS.flatMap(([k, n]) => Array<Kind>(n).fill(k)));
  const sides = rng.shuffle([...Array<boolean>(nAfter).fill(true), ...Array<boolean>(RANDOM_TOTAL - nAfter).fill(false)]);
  const plans: Plan[] = kinds.map((kind, i) => ({ kind, after: sides[i]!, anniv: false, forced: [] }));
  const left = { M722: FORCED_EACH, M7221: FORCED_EACH, anniv: 3 };
  for (const p of plans) {
    if (p.kind === "INJ" && !p.after && left.M722 > 0) { p.forced = ["M722"]; left.M722--; }
    else if (p.kind === "INJ" && p.after && left.M7221 > 0) { p.forced = ["M7221"]; left.M7221--; }
    else if (p.kind === "GEN" && !p.after && left.anniv > 0) { p.anniv = true; left.anniv--; }
  }
  return plans;
}
