// Generates the goldens in data/expected/ (DATA.md section 10). Build-side only; never ships.
//   ./lab run pipeline && bun tools/gen-expected.ts     write the six goldens from the pipeline run in out/
//   bun tools/gen-expected.ts --check                   fail if data/expected/ differs from a fresh generation
// Deterministic: the same fixtures and code give the same bytes. Reads out/ (the pipeline run) and
// data/fixtures/appeals.jsonl; calls ./lab run edits and ./lab run adjudication for the corrected appeal claims (W3-3).

import { cpSync, mkdirSync, readFileSync, writeFileSync } from "node:fs";
import { join, resolve } from "node:path";
import { spawnSync } from "node:child_process";

const ROOT = resolve(import.meta.dir, "..");
type Rec = Record<string, any>;

const read = (path: string): string => readFileSync(join(ROOT, path), "utf8");
const lines = (text: string): string[] => text.split("\n").filter((l) => l.trim() !== "");
const records = (path: string): Rec[] => lines(read(path)).map((l) => JSON.parse(l));

// CON-2 / G-5: keys sorted at every depth, no spaces, one record per line.
function canon(value: unknown): string {
  if (Array.isArray(value)) return `[${value.map(canon).join(",")}]`;
  if (value !== null && typeof value === "object") {
    const o = value as Rec;
    return `{${Object.keys(o).sort().map((k) => `${JSON.stringify(k)}:${canon(o[k])}`).join(",")}}`;
  }
  return JSON.stringify(value);
}
const jsonl = (rows: string[]): string => rows.map((r) => `${r}\n`).join("");
const pretty = (value: unknown): string => `${JSON.stringify(JSON.parse(canon(value)), null, 2)}\n`;

function stage(name: string, args: string[], input: string): string {
  const done = spawnSync("./lab", ["run", name, ...args], { cwd: ROOT, input, encoding: "utf8" });
  if (done.status !== 0) {
    console.error(`gen-expected: ./lab run ${name} exited ${done.status}\n${done.stderr}`);
    process.exit(1);
  }
  return done.stdout;
}

const sum = (xs: number[]): number => xs.reduce((a, b) => a + b, 0);

function counts(): Rec {
  const rejects = records("out/rejects.jsonl");
  const refused = (s: string): number => rejects.filter((r) => r.stage === s).length;
  const n = (path: string): number => lines(read(path)).length;
  const edited = records("out/edited.jsonl");
  const adjudicated = records("out/adjudicated.jsonl");
  const audited = records("out/audited.jsonl");
  return {
    claims_in: n("data/fixtures/claims.jsonl"),
    intake: { in: n("data/fixtures/claims.jsonl"), out: n("out/claim.jsonl"), rejected: refused("intake") },
    coding: { in: n("out/claim.jsonl"), out: n("out/coded.jsonl"), rejected: refused("coding") },
    edits: {
      in: n("out/coded.jsonl"), out: edited.length,
      denied_lines: sum(edited.map((r) => r.edits.lines.filter((l: Rec) => l.status === "deny").length)),
    },
    adjudication: {
      in: edited.length, out: adjudicated.length,
      denied_lines: sum(adjudicated.map((r) => r.adjudication.lines.filter((l: Rec) => "denial" in l).length)),
    },
    // AUD-2: "A count of findings counts distinct findings". A finding is written on every claim in its evidence, so the same
    // finding sits on several claims: `findings` counts each once, `claims_with_findings` counts the claims that carry one
    // (the placements). P-1 conserves records, so it checks both (W3-F-2).
    audit: {
      in: adjudicated.length, out: audited.length,
      findings: new Set(audited.flatMap((r) => r.audit.findings.map((f: Rec) => canon(f)))).size,
      claims_with_findings: audited.filter((r) => r.audit.findings.length > 0).length,
    },
  };
}

function controlTotals(): Rec {
  const rows = records("out/audited.jsonl").flatMap((r) =>
    r.lines.map((line: Rec) => {
      const adj = r.adjudication.lines.find((a: Rec) => a.line === line.line) as Rec;
      const group = (g: string): number => sum(adj.adjustments.filter((a: Rec) => a.group === g).map((a: Rec) => a.amount_cents));
      return { member: r.member.member_id as string, billed_cents: line.billed_cents as number, paid_cents: adj.paid_cents as number, PLAN_cents: group("PLAN"), MEMB_cents: group("MEMB") };
    }));
  const total = (rs: Rec[]): Rec => ({
    billed_cents: sum(rs.map((r) => r.billed_cents)), paid_cents: sum(rs.map((r) => r.paid_cents)),
    PLAN_cents: sum(rs.map((r) => r.PLAN_cents)), MEMB_cents: sum(rs.map((r) => r.MEMB_cents)),
  });
  const members: Rec = {};
  for (const m of [...new Set(rows.map((r) => r.member))].sort()) members[m] = total(rows.filter((r) => r.member === m));
  return { plan: total(rows), members };
}

// W3-3: the corrected claim for each appeal that carries correcting evidence, run through the real edits and
// adjudication stages. A coverage correction changes the member's table row, so that appeal gets its own plan copy.
function readjudicated(): string[] {
  const coded = new Map(records("out/coded.jsonl").map((r) => [r.claim_id as string, r]));
  const seen = new Set<string>();
  const out: string[] = [];
  for (const appeal of records("data/fixtures/appeals.jsonl")) {
    if (seen.has(appeal.appeal_id)) continue;
    seen.add(appeal.appeal_id);
    const ev = appeal.evidence as Rec;
    const claim = structuredClone(coded.get(appeal.claim_id)) as Rec;
    const line = claim.lines.find((l: Rec) => l.line === appeal.line) as Rec;
    let plan = "data/plan";
    if (ev.proof_of_receipt_date !== undefined) claim.received_date = ev.proof_of_receipt_date;
    else if (ev.units_correction !== undefined) {
      // W3-F-6: the provider cannot be paid for the units it gave up, so the charge shrinks with them (whole cents, rounded down).
      line.billed_cents = Math.floor((line.billed_cents * ev.units_correction) / line.units);
      line.units = ev.units_correction;
    } else if (ev.pos_correction !== undefined) line.pos = ev.pos_correction;
    else if (ev.coverage_correction !== undefined) {
      plan = `out/plan-${appeal.appeal_id}`;
      cpSync(join(ROOT, "data/plan"), join(ROOT, plan), { recursive: true });
      const table = join(ROOT, plan, "members.jsonl");
      const fixed = lines(readFileSync(table, "utf8")).map((l) => {
        const m = JSON.parse(l) as Rec;
        if (m.member_id === claim.member.member_id) m.coverage_end = ev.coverage_correction;
        return canon(m);
      });
      writeFileSync(table, jsonl(fixed));
    } else continue; // a note only: nothing to correct
    const edited = stage("edits", ["--plan", plan], `${canon(claim)}\n`);
    out.push(...lines(stage("adjudication", ["--plan", plan], edited)));
  }
  return out;
}

function generate(): Record<string, string> {
  mkdirSync(join(ROOT, "out"), { recursive: true });
  const pipeline = [...lines(read("out/audited.jsonl")), ...lines(read("out/rejects.jsonl"))].sort();
  return {
    "coded.jsonl": read("out/coded.jsonl"),
    "adjudicated.jsonl": read("out/adjudicated.jsonl"),
    "readjudicated.jsonl": jsonl(readjudicated()),
    "pipeline.jsonl": jsonl(pipeline),
    "counts.json": pretty(counts()),
    "control-totals.json": pretty(controlTotals()),
  };
}

const files = generate();
const dir = join(ROOT, "data", "expected");
if (process.argv.includes("--check")) {
  const bad = Object.entries(files).filter(([name, text]) => {
    try { return readFileSync(join(dir, name), "utf8") !== text; } catch { return true; }
  });
  if (bad.length > 0) { console.error(`gen-expected: data/expected differs: ${bad.map(([n]) => n).join(", ")}`); process.exit(1); }
  console.log("data/expected matches the pipeline run");
} else {
  mkdirSync(dir, { recursive: true });
  for (const [name, text] of Object.entries(files)) writeFileSync(join(dir, name), text);
  console.log(`wrote ${Object.keys(files).length} files to data/expected`);
}
