// Deals procedure lines and places of service for the random clean claims. Decks guarantee that every one of the 55
// fee-schedule codes and all eight places of service turn up (DATA.md 7.6, line 122).
import type { Kind } from "./dx";
import { addDays } from "./dates";
import { type Ctx, priced } from "./ctx";
import type { Line } from "./model";
import { Deck } from "./rng";
import { pairsWith } from "./tables";

export const HCPCS_CLASS: Record<Exclude<Kind, "GEN">, string[]> = {
  PREV: ["G0008", "G0009", "G0438", "G0439", "G0101", "Q0091", "G0102", "G0103", "G0121"],
  DIAB: ["A4253", "A4206", "J1815"],
  INJ: ["E0114", "E0100", "E0105", "L1830", "Q0092", "J2270", "A4550"],
  INF: ["J0696", "J0120", "A4310", "J3420", "J1100", "V2020"],
};
export const MIN_AGE: Record<Kind, number> = { PREV: 45, DIAB: 18, INJ: 5, INF: 18, GEN: 0 };
const POS_BY_KIND: Record<Kind, string[]> = {
  PREV: ["11", "11", "11", "10", "02"], DIAB: ["12", "11"], INJ: ["11", "12", "22", "23", "21", "19"],
  INF: ["11", "11", "21", "22", "23"], GEN: ["11", "12", "10", "02", "21", "22", "23", "19"],
};
const NEVER_TOGETHER = [["G0438", "G0439"]]; // an initial and a subsequent wellness visit on one day make no sense

export class Dealer {
  private byKind: Partial<Record<Kind, Deck<string>>> = {};
  private pos: Record<Kind, Deck<string>>;
  private zz: Deck<string>;

  constructor(private readonly ctx: Ctx) {
    const { rng, t } = ctx;
    for (const k of Object.keys(HCPCS_CLASS) as (keyof typeof HCPCS_CLASS)[]) this.byKind[k] = new Deck(HCPCS_CLASS[k], rng);
    this.zz = new Deck(t.feeCodes.filter((c) => c.startsWith("ZZ")), rng);
    this.pos = Object.fromEntries((Object.keys(POS_BY_KIND) as Kind[]).map((k) => [k, new Deck(POS_BY_KIND[k], rng)])) as Record<Kind, Deck<string>>;
  }

  private units(code: string): number {
    const u = this.ctx.rng.pick([1, 1, 1, 1, 2, 2, 3]);
    const limit = this.ctx.t.limits.get(code)?.limit;
    return limit === undefined ? u : Math.max(1, Math.min(u, limit));
  }

  // 1 to 3 distinct lines: no PTP pair on the claim, no code twice, units inside any limit.
  lines(kind: Kind, dos: string): Line[] {
    const n = this.ctx.rng.pick([1, 1, 1, 1, 2, 2, 2, 3]);
    const codes: string[] = [];
    for (let i = 0; i < n; i++) {
      const own = this.byKind[kind as Exclude<Kind, "GEN">];
      const roomy = kind !== "GEN" && HCPCS_CLASS[kind].some((c) => this.fits(c, codes));
      const deck = own !== undefined && roomy && (i === 0 || this.ctx.rng.chance(0.4)) ? own : this.zz;
      codes.push(deck.draw((c) => this.fits(c, codes)));
    }
    return codes.map((code) => priced(this.ctx, code, dos, this.pos[kind].draw(), this.units(code)));
  }

  private fits(code: string, have: readonly string[]): boolean {
    const clash = NEVER_TOGETHER.some(([a, b]) => (code === a && have.includes(b!)) || (code === b && have.includes(a!)));
    return !have.includes(code) && !clash && !pairsWith(this.ctx.t, code, have);
  }
}

export const dayIn = (ctx: Ctx, from: string, to: string): string => {
  const span = (Date.parse(`${to}T00:00:00Z`) - Date.parse(`${from}T00:00:00Z`)) / 86_400_000;
  return addDays(from, ctx.rng.int(0, span));
};
