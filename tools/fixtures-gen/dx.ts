// The curated diagnosis list for clean claims (DATA.md section 4: 40 to 60 real codes, each billable in the release for
// its date, none in an age list except Z0000 for adults) and the rules that pair diagnoses with procedures.
import { Deck, type Rng } from "./rng";
import { billableOn, type Tables } from "./tables";

export type Kind = "PREV" | "DIAB" | "INJ" | "INF" | "GEN";

export const INJ7 = [
  "S52501A", "S72001A", "T360X1A", "S0990XA", "S82101A", "S8010XA", "S93401A", "S6000XA", "S8990XA", "T391X1A",
  "S060X0A", "S9031XA", "S7001XA", "S42001A", "S62101A",
];
export const EXT = "W010XXA"; // external cause: never first (COD-4)
export const PREV_DX: Record<string, string> = {
  G0008: "Z23", G0009: "Z23", G0438: "Z0000", G0439: "Z0000", G0101: "Z1231", Q0091: "Z124", G0102: "Z125", G0103: "Z125", G0121: "Z1211",
};
export const INFX = ["N390", "J189", "L03115", "J069", "J0190", "H6690", "B349", "N3000", "J029"];
export const CHRONIC = [
  "I10", "E119", "E1165", "E785", "K219", "G4733", "F329", "E039", "J449", "D649", "E538", "I4891", "M2550", "M5450", "R5383", "R071", "R109", "G8929",
];
export const SINGLE_RELEASE = ["M722", "M7221"]; // billable in exactly one release (DATA.md 7.9)
export const CURATED = [...INJ7, EXT, ...new Set(Object.values(PREV_DX)), ...INFX, ...CHRONIC, ...SINGLE_RELEASE];
const INJECTION_DX = ["N390", "J189", "L03115"]; // DATA.md 7.7: J0696 goes with an infection

export class DxPicker {
  private decks: Record<"inj" | "infx" | "chronic" | "diab" | "inj3" | "urin" | "b12", Deck<string>>;

  constructor(private readonly rng: Rng, private readonly t: Tables) {
    this.decks = {
      inj: new Deck(INJ7, rng), infx: new Deck(INFX, rng), chronic: new Deck(CHRONIC, rng),
      diab: new Deck(["E119", "E1165"], rng), inj3: new Deck(INJECTION_DX, rng),
      urin: new Deck(["N3000", "N390"], rng), b12: new Deck(["E538", "D649"], rng),
    };
  }

  // 1 to 4 distinct codes, all billable on dos; Z0000 first for a wellness visit; forced codes go second.
  pick(kind: Kind, dos: string, codes: readonly string[], forced: readonly string[]): string[] {
    const out: string[] = [];
    const ok = (c: string): boolean => billableOn(this.t, c, dos) && !out.includes(c);
    if (codes.includes("G0438") || codes.includes("G0439")) out.push("Z0000");
    for (const c of codes) {
      const z = PREV_DX[c];
      if (z !== undefined && ok(z)) out.push(z);
    }
    const primary = this.primary(kind, codes);
    if (primary !== undefined) out.push(primary.draw(ok));
    for (let k = this.rng.int(0, kind === "PREV" ? 1 : 2); k > 0; k--) out.push(this.secondary(kind).draw(ok));
    if (kind === "INJ" && !out.includes(EXT) && this.rng.chance(0.35) && ok(EXT)) out.splice(1, 0, EXT);
    out.splice(Math.min(1, out.length), 0, ...forced.filter((f) => ok(f)));
    return [...new Set(out)].slice(0, 4);
  }

  private primary(kind: Kind, codes: readonly string[]): Deck<string> | undefined {
    if (kind === "INJ") return this.decks.inj;
    if (kind === "DIAB") return this.decks.diab;
    if (kind === "GEN") return this.decks.chronic;
    if (kind !== "INF") return undefined;
    if (codes.includes("J0696")) return this.decks.inj3;
    return codes.includes("A4310") ? this.decks.urin : codes.includes("J3420") ? this.decks.b12 : this.decks.infx;
  }

  private secondary(kind: Kind): Deck<string> {
    if (kind === "INF" || (kind === "GEN" && this.rng.chance(0.4))) return this.decks.infx;
    return this.decks.chronic;
  }
}
