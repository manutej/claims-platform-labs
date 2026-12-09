// Edge cases refused at intake (INT-1, INT-2, INT-3) and by coding (COD-2 to COD-5): 21 claims.
import { addDays, ageAt } from "./dates";
import type { Ctx } from "./ctx";
import { dayIn } from "./deal";
import { covered, settled } from "./tables";
import { anyDay, edge, flat, AFTER, BEFORE } from "./edge-base";
import { fictionalCheckDigit, fictionalNpi, realNpiCheckDigit } from "../ids";

function intake1(ctx: Ctx): void {
  const stem = fictionalNpi(2).slice(0, 9); // 190000002
  const bad = [...Array(10).keys()].find((d) => d !== fictionalCheckDigit(stem) && d !== realNpiCheckDigit(stem))!;
  const lead3 = "3" + stem.slice(1);
  const npis = [stem + bad, lead3 + fictionalCheckDigit(lead3), stem]; // wrong digit, leading 3, nine digits
  npis.forEach((npi, i) => edge(ctx, "INT-1", `int1-${i}`, { dos: dayIn(ctx, ...BEFORE), billing: npi }));
}

// Two exact copies of clean claims, received two days after the original (INT-2 rejects only a full match).
function intake2(ctx: Ctx): void {
  const pool = ctx.claims.filter((c) => c.tag.startsWith("r") && c.label === "clean" && c.lines.length === 1 && c.created < "2026-11-25");
  for (const orig of ctx.rng.shuffle(pool).slice(0, 2)) {
    ctx.claims.push({ ...orig, tag: `dup-${orig.tag}`, label: "INT-2", seq: ctx.claims.length, created: addDays(orig.created, 2) });
  }
}

function intake3(ctx: Ctx): void {
  const c = (net: string | undefined, code: string, dos: string) => edge(ctx, "INT-3", `int3-${code}`, { dos, lines: [{ ...flat(code, 18500), net }] });
  c("185.005", "ZZ111", dayIn(ctx, ...BEFORE));
  c(undefined, "Z9999", dayIn(ctx, ...BEFORE));
  c(undefined, "G9999X", dayIn(ctx, ...AFTER));
  c(undefined, "C5271", "2026-01-15");
}

function coding(ctx: Ctx): void {
  const dx = (label: string, codes: string[], dos: string) => edge(ctx, label, `${label}-${codes.join("")}`, { dos, dx: codes });
  dx("COD-2", ["S72001"], dayIn(ctx, ...BEFORE));
  dx("COD-2", ["T360X1"], dayIn(ctx, ...AFTER));
  dx("COD-2", ["A00"], dayIn(ctx, ...BEFORE));
  dx("COD-3", ["M722"], "2026-10-01");
  dx("COD-3", ["I420"], "2026-11-15");
  dx("COD-3", ["M7221"], "2026-09-30");
  dx("COD-3", ["I4201"], "2026-08-20");
  dx("COD-4", ["W010XXA", "S52501A"], anyDay(ctx)); // external cause first
  dx("COD-4", ["E119", "I10", "E119"], anyDay(ctx)); // a repeated code
  for (const [code, age] of [["Z00129", 18], ["Z3800", 1], ["O0900", 65]] as const) {
    // A member of exactly that age is free on only some days: try days until one has one.
    const dos = Array.from({ length: 40 }, () => dayIn(ctx, "2026-06-15", "2026-12-05"))
      .find((d) => ctx.t.members.some((m) => settled(ctx.t, m) && covered(m, d) && ageAt(m.dob, d) === age && !ctx.used.has(`${m.id}|${d}`)));
    edge(ctx, "COD-5", `cod5-${code}`, { dos: dos ?? "2026-06-15", wish: { exactAge: age }, dx: [code] });
  }
}

export function intakeAndCodingEdges(ctx: Ctx): void {
  intake1(ctx);
  intake2(ctx);
  intake3(ctx);
  coding(ctx);
}
