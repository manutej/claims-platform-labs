// Puts the pieces together: 200 clean claims, 36 edge cases, file order, ids, labels and appeals.
import { buildAppeals } from "./appeals";
import { newCtx, type Ctx } from "./ctx";
import { DxPicker } from "./dx";
import { intakeAndCodingEdges } from "./edge-intake";
import { planEdges } from "./edge-plan";
import { jsonLines, toFhir, type Claim } from "./model";
import { randomClaims } from "./random";
import { RANDOM_TOTAL, shuffleKinds } from "./schedule";
import { selfCheck } from "./selfcheck";
import { structuralClean } from "./specials";
import { FY2027_START, loadTables } from "./tables";
import { claimId } from "../ids";

export type Output = Record<"claims.jsonl" | "labels.jsonl" | "appeals.jsonl", string>;
const CLEAN_BEFORE = 110;
const CLEAN_AFTER = 90;

function cleanClaims(ctx: Ctx): void {
  const picker = new DxPicker(ctx.rng, ctx.t);
  structuralClean(ctx, picker);
  const after = ctx.claims.filter((c) => c.dos >= FY2027_START).length;
  const nAfter = CLEAN_AFTER - after;
  if (CLEAN_BEFORE - (ctx.claims.length - after) + nAfter !== RANDOM_TOTAL) throw new Error("clean claim counts do not add up");
  randomClaims(ctx, picker, shuffleKinds(ctx.rng, nAfter));
}

export function build(seed: number, root: string): Output {
  const ctx = newCtx(seed, loadTables(root));
  cleanClaims(ctx);
  intakeAndCodingEdges(ctx);
  planEdges(ctx);
  selfCheck(ctx);
  const ordered: Claim[] = [...ctx.claims].sort((a, b) => (a.created === b.created ? a.seq - b.seq : a.created < b.created ? -1 : 1));
  const named = ordered.map((claim, i) => ({ claim, id: claimId(2026, i + 1) }));
  return {
    "claims.jsonl": jsonLines(named.map((n) => toFhir(n.claim, n.id))),
    "labels.jsonl": jsonLines(named.map((n) => ({ case: n.claim.label, claim_id: n.id }))),
    "appeals.jsonl": jsonLines(buildAppeals(new Map(named.map((n) => [n.claim.tag, n])))),
  };
}
