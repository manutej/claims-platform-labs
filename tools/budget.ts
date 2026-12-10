// Complexity budget check (cell 0.5; ARCHITECTURE.md section 9).
//   bun tools/budget.ts [--root <dir>]
// Reads <root>/budget.json, counts product lines in libs/*/src and parts/*/src
// (blank and comment-only lines excluded, tests excluded), prints a table,
// exits 1 naming any part over its cap or the total over its cap.
import { existsSync, readdirSync, readFileSync, statSync } from "node:fs";
import { join, resolve } from "node:path";

interface Budget {
  total: number;
  parts: Record<string, number>;
  maxFunctionLines?: number;
}

function parseRoot(argv: string[]): string {
  const i = argv.indexOf("--root");
  const value = i >= 0 ? argv[i + 1] : undefined;
  if (i >= 0 && value === undefined) fail("--root needs a directory");
  return resolve(value ?? process.cwd());
}

function fail(msg: string): never {
  console.error(`budget: ${msg}`);
  process.exit(2);
}

function loadBudget(root: string): Budget {
  const path = join(root, "budget.json");
  if (!existsSync(path)) fail(`missing ${path}`);
  const raw: unknown = JSON.parse(readFileSync(path, "utf8"));
  if (typeof raw !== "object" || raw === null) fail("budget.json must be an object");
  const o = raw as Record<string, unknown>;
  if (typeof o.total !== "number") fail("budget.json: total must be a number");
  if (typeof o.parts !== "object" || o.parts === null) fail("budget.json: parts must be an object");
  const parts: Record<string, number> = {};
  for (const [k, v] of Object.entries(o.parts as Record<string, unknown>)) {
    if (typeof v !== "number") fail(`budget.json: cap for ${k} must be a number`);
    parts[k] = v;
  }
  const maxFunctionLines = typeof o.maxFunctionLines === "number" ? o.maxFunctionLines : undefined;
  return { total: o.total, parts, maxFunctionLines };
}

function walk(dir: string): string[] {
  const out: string[] = [];
  for (const name of readdirSync(dir).sort()) {
    const p = join(dir, name);
    if (statSync(p).isDirectory()) {
      if (name === "test" || name === "tests" || name === "__pycache__") continue;
      out.push(...walk(p));
    } else out.push(p);
  }
  return out;
}

function isTestFile(path: string): boolean {
  return /(^|\/)test_[^/]*\.py$/.test(path) || /_test\.py$/.test(path) || /Tests?\.java$/.test(path);
}

export function countPython(text: string): number {
  return text.split("\n").filter((l) => {
    const t = l.trim();
    return t !== "" && !t.startsWith("#");
  }).length;
}

export function countJava(text: string): number {
  let inBlock = false;
  let count = 0;
  for (const line of text.split("\n")) {
    let rest = line;
    let hasCode = false;
    while (rest.length > 0) {
      if (inBlock) {
        const end = rest.indexOf("*/");
        if (end < 0) { rest = ""; break; }
        inBlock = false;
        rest = rest.slice(end + 2);
        continue;
      }
      const t = rest.trimStart();
      if (t === "" || t.startsWith("//")) break;
      if (t.startsWith("/*")) {
        inBlock = true;
        rest = t.slice(2);
        continue;
      }
      hasCode = true;
      // Code present; still scan for a block opening later on the line.
      const open = rest.indexOf("/*");
      const lineC = rest.indexOf("//");
      if (open >= 0 && (lineC < 0 || open < lineC)) {
        inBlock = true;
        rest = rest.slice(open + 2);
      } else break;
    }
    if (hasCode) count++;
  }
  return count;
}

function countFile(path: string): number {
  if (isTestFile(path)) return 0;
  const text = readFileSync(path, "utf8");
  if (path.endsWith(".py")) return countPython(text);
  if (path.endsWith(".java")) return countJava(text);
  return 0;
}

function discoverParts(root: string): string[] {
  const found: string[] = [];
  for (const group of ["libs", "parts"]) {
    const g = join(root, group);
    if (!existsSync(g)) continue;
    for (const name of readdirSync(g).sort()) {
      if (existsSync(join(g, name, "src"))) found.push(`${group}/${name}`);
    }
  }
  return found;
}

function main(): void {
  const root = parseRoot(process.argv.slice(2));
  const budget = loadBudget(root);
  const names = [...new Set([...discoverParts(root), ...Object.keys(budget.parts)])].sort();
  const problems: string[] = [];
  let total = 0;
  const rows: string[] = [];
  for (const name of names) {
    const src = join(root, name, "src");
    const n = existsSync(src) ? walk(src).reduce((s, f) => s + countFile(f), 0) : 0;
    total += n;
    const cap = budget.parts[name];
    const over = cap !== undefined && n > cap;
    if (over) problems.push(`FAIL ${name}: ${n} lines, cap ${cap}`);
    rows.push(`${name.padEnd(24)} ${String(n).padStart(6)} / ${cap === undefined ? "-" : String(cap)}${over ? "  OVER" : ""}`);
  }
  console.log(`${"part".padEnd(24)} ${"lines".padStart(6)} / cap`);
  for (const r of rows) console.log(r);
  console.log(`${"total".padEnd(24)} ${String(total).padStart(6)} / ${budget.total}`);
  if (total > budget.total) problems.push(`FAIL total: ${total} lines, cap ${budget.total}`);
  // TODO(cell 0.5): enforce budget.maxFunctionLines (per-function length); not covered by the red tests yet.
  for (const p of problems) console.error(p);
  process.exit(problems.length > 0 ? 1 : 0);
}

main();
