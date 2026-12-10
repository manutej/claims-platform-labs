// Generates data/fixtures/{claims,labels,appeals}.jsonl (DATA.md section 4 and 7.2). Build-side only; never ships.
//   bun tools/gen-fixtures.ts --seed <n> --out <dir>   write the three files at the top of <dir>
//   bun tools/gen-fixtures.ts --check [--seed <n>]      fail if data/fixtures/ differs from the generator (seed 1 by default)
// Deterministic: the same seed gives the same bytes. Reads only data/plan, data/icd10cm and data/mce.

import { mkdirSync, readFileSync, writeFileSync } from "node:fs";
import { join, resolve } from "node:path";
import { build } from "./fixtures-gen/build";

const ROOT = resolve(import.meta.dir, "..");

function option(name: string): string | undefined {
  const i = process.argv.indexOf(name);
  return i >= 0 ? process.argv[i + 1] : undefined;
}

function fail(message: string): never {
  console.error(`gen-fixtures: ${message}`);
  process.exit(1);
}

function main(): void {
  const seed = Number(option("--seed") ?? "1");
  if (!Number.isInteger(seed) || seed < 0) fail("--seed needs a non-negative integer");
  const files = build(seed, ROOT);
  if (process.argv.includes("--check")) {
    const dir = join(ROOT, "data", "fixtures");
    const bad = Object.entries(files).filter(([name, text]) => {
      try { return readFileSync(join(dir, name), "utf8") !== text; } catch { return true; }
    });
    if (bad.length > 0) fail(`data/fixtures differs from --seed ${seed}: ${bad.map(([n]) => n).join(", ")}`);
    console.log(`data/fixtures matches --seed ${seed}`);
    return;
  }
  const out = option("--out");
  if (out === undefined) fail("--out <dir> is required (or --check)");
  mkdirSync(out, { recursive: true });
  for (const [name, text] of Object.entries(files)) writeFileSync(join(out, name), text);
  console.log(`wrote ${Object.keys(files).length} files to ${out}`);
}

main();
