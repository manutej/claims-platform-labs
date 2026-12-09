// Which side of 2026-10-01 each random clean claim falls on, which slots must carry M722 or M7221, and which are anniversary claims.
import type { Rng } from "./rng";

const FORCED_EACH = 4; // DATA.md 7.9 asks for at least 3 on each side
const ANNIVERSARY = 3; // DATA.md section 4: exactly 3 claims received on the anniversary of the date of service

export interface Plan { after: boolean; anniv: boolean; forced?: string }

export function shuffleSides(rng: Rng, nAfter: number, total: number): Plan[] {
  const sides = rng.shuffle([...Array<boolean>(nAfter).fill(true), ...Array<boolean>(total - nAfter).fill(false)]);
  const plans: Plan[] = sides.map((after) => ({ after, anniv: false }));
  const left = { M722: FORCED_EACH, M7221: FORCED_EACH, anniv: ANNIVERSARY };
  for (const p of plans) {
    if (!p.after && left.M722 > 0) { p.forced = "M722"; left.M722--; }
    else if (p.after && left.M7221 > 0) { p.forced = "M7221"; left.M7221--; }
    else if (!p.after && left.anniv > 0) { p.anniv = true; left.anniv--; }
  }
  return plans;
}
