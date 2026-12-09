// The 170 random clean claims: a schedule of kinds and release sides, then one claim per plan entry.
import { addOneYear } from "./dates";
import { add, pickMember, pickProvider, receivedDate, type Ctx } from "./ctx";
import { Dealer, dayIn, MIN_AGE } from "./deal";
import { DxPicker, type Kind } from "./dx";
import { FY2027_START } from "./tables";

export interface Plan { kind: Kind; after: boolean; anniv: boolean; forced: string[] }

const WINDOWS = {
  before: ["2025-10-01", "2026-09-30"], after: [FY2027_START, "2026-12-05"], anniv: ["2025-10-01", "2025-12-04"],
} as const;

export function randomClaims(ctx: Ctx, picker: DxPicker, plans: Plan[]): void {
  const dealer = new Dealer(ctx);
  plans.forEach((plan, i) => {
    const [from, to] = WINDOWS[plan.anniv ? "anniv" : plan.after ? "after" : "before"];
    const dos = dayIn(ctx, from, to);
    const lines = dealer.lines(plan.kind, dos);
    const dx = picker.pick(plan.kind, dos, lines.map((l) => l.code), plan.forced);
    const member = pickMember(ctx, dos, { minAge: MIN_AGE[plan.kind] });
    add(ctx, {
      tag: `r${i}`, label: "clean", member, billing: pickProvider(ctx, member), dos, dx, lines,
      created: plan.anniv ? addOneYear(dos) : receivedDate(ctx, dos),
    });
  });
}
