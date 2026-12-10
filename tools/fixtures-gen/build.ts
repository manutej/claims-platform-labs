// Puts the pieces together: 200 clean claims, 36 edge cases, file order, ids, labels and appeals.
import { buildAppeals } from "./appeals";
import { newCtx, type Ctx } from "./ctx";
import { writeRaw } from "./dx";
import { intakeAndCodingEdges } from "./edge-intake";
import { planEdges } from "./edge-plan";
import { jsonLines, toFhir, type Claim } from "./model";
import { randomClaims } from "./random";
import { shuffleSides } from "./schedule";
import { scenarioCheck, selfCheck } from "./selfcheck";
import { structuralClean } from "./specials";
import { FY2027_START, loadTables } from "./tables";
import { claimId } from "../ids";

export type Output = Record<"claims.jsonl" | "labels.jsonl" | "appeals.jsonl", string>;
const CLEAN_BEFORE = 110;
const CLEAN_AFTER = 90;

function cleanClaims(ctx: Ctx): void {
  structuralClean(ctx);
  const after = ctx.claims.filter((c) => c.dos >= FY2027_START).length;
  const nAfter = CLEAN_AFTER - after;
  const total = CLEAN_BEFORE + CLEAN_AFTER - ctx.claims.length;
  if (nAfter < 0 || nAfter > total) throw new Error("clean claim counts do not add up");
  randomClaims(ctx, shuffleSides(ctx.rng, nAfter, total));
}

export function build(seed: number, root: string): Output {
  const ctx = newCtx(seed, loadTables(root));
  cleanClaims(ctx);
  intakeAndCodingEdges(ctx);
  planEdges(ctx);
  writeRaw(ctx);
  selfCheck(ctx);
  scenarioCheck(ctx);
  const ordered: Claim[] = [...ctx.claims].sort((a, b) => (a.created === b.created ? a.seq - b.seq : a.created < b.created ? -1 : 1));
  const named = ordered.map((claim, i) => ({ claim, id: claimId(2026, i + 1) }));
  return {
    "claims.jsonl": jsonLines(named.map((n) => toFhir(n.claim, n.id))),
    "labels.jsonl": jsonLines(named.map((n) => ({ case: n.claim.label, claim_id: n.id }))),
    "appeals.jsonl": jsonLines(buildAppeals(new Map(named.map((n) => [n.claim.tag, n])))),
  };
}
