// Acceptance test for tools/budget.ts (cell 0.5). RED cell: written before the CLI exists.
//
// Contract under test:
//   bun tools/budget.ts --root <dir>
//   reads <dir>/budget.json: {"total": N, "parts": {"<path>": cap, ...}, "maxFunctionLines": 40}
//   counts product lines in libs/*/src and parts/*/src, excluding blank lines and comment-only
//   lines (Python `#`; Java `//` and block comments).
//   Exit 0 and a table when every cap and the total hold.
//   Exit 1 naming the part and its count when a part is over its cap, or naming the total when it is over.
//
// Every test spawns the CLI and asserts on exit code and output, so a missing tools/budget.ts
// fails as an assertion (exit code 1 where 0 or 1 was expected with no table), not as a collection error.

import { describe, expect, test } from "bun:test";
import { join, resolve } from "node:path";

const TOOLS = import.meta.dir;
const REPO = resolve(TOOLS, "..");
const FIXTURES = join(TOOLS, "fixtures", "budget");

function runBudget(root: string) {
  const proc = Bun.spawnSync(["bun", "tools/budget.ts", "--root", root], {
    cwd: REPO,
    stdout: "pipe",
    stderr: "pipe",
  });
  const stdout = proc.stdout.toString();
  const stderr = proc.stderr.toString();
  return { code: proc.exitCode, stdout, stderr, combined: stdout + stderr };
}

// The line of a table or report that mentions a part; empty string if none.
function lineFor(text: string, needle: string): string {
  return text.split("\n").find((l) => l.includes(needle)) ?? "";
}

describe("budget: ok tree (within every cap)", () => {
  const fx = join(FIXTURES, "ok");
  const r = runBudget(fx);

  test("exits 0 when every part and the total are within budget", () => {
    expect(r.code).toBe(0);
  });

  test("prints a table with a row per part (stdout)", () => {
    expect(r.stdout).toContain("libs/money");
    expect(r.stdout).toContain("parts/intake");
  });

  // Hand count for fixtures/budget/ok/parts/intake/src/intake_clean.py (16 physical lines):
  //   1 "# Intake cleanup helpers."            comment-only  -> not counted
  //   2 ""                                    blank         -> not counted
  //   3 "import json"                         code          -> 1
  //   4 ""                                    blank         -> not counted
  //   5 "# Canonical form: ..."               comment-only  -> not counted
  //   6 "def canon(obj):"                     code          -> 2
  //   7 "    # keep ascii as-is"              comment-only  -> not counted
  //   8 "    text = json.dumps("              code          -> 3
  //   9 "        obj,"                        code          -> 4
  //  10 "        sort_keys=True,"             code          -> 5
  //  11 "        separators=(\",\", \":\"),"  code          -> 6
  //  12 "    )"                               code          -> 7
  //  13 ""                                    blank         -> not counted
  //  14 "    return text  # trailing ..."     code (trailing comment does not make the line a comment) -> 8
  //  15 ""                                    blank         -> not counted
  //  16 "# end"                               comment-only  -> not counted
  // Total for this file: 8 product lines.
  test("counts 8 product lines in parts/intake (blanks and comment-only lines excluded)", () => {
    const row = lineFor(r.stdout, "parts/intake");
    expect(row, "no table row for parts/intake in stdout").not.toBe("");
    expect(row).toMatch(/\b8\b/);
  });

  // Hand count for fixtures/budget/ok/libs/money/src/Money.java (14 physical lines):
  //   1-3  "/*" ... " */"  block comment            -> not counted (3)
  //   4    "package claims.money;"                  -> 1
  //   5    ""                                       blank
  //   6    "// Rounds half up."                     comment-only
  //   7    "public final class Money {"             -> 2
  //   8    "    /* not a constructor target */"     comment-only (block on one line)
  //   9    "    private Money() {}"                 -> 3
  //  10    ""                                       blank
  //  11    "    public static long pct(...) {"      -> 4
  //  12    "        return (amount * bps ...);"     -> 5
  //  13    "    }"                                  -> 6
  //  14    "}"                                       -> 7
  // Total for this file: 7 product lines.
  test("counts 7 product lines in libs/money (Java block and line comments excluded)", () => {
    const row = lineFor(r.stdout, "libs/money");
    expect(row, "no table row for libs/money in stdout").not.toBe("");
    expect(row).toMatch(/\b7\b/);
  });

  test("table total is 15 (7 + 8)", () => {
    expect(r.stdout).toMatch(/\b15\b/);
  });
});

describe("budget: over tree (one planted over-cap file)", () => {
  // over/ = ok/ plus parts/intake/src/planted_over.py: 25 product lines (x_01 .. x_25).
  // parts/intake = 8 + 25 = 33 product lines, cap 30 -> over by 3.
  const fx = join(FIXTURES, "over");
  const r = runBudget(fx);

  test("exits 1 when a part is over its cap", () => {
    // A missing CLI also exits 1; guard so this can only pass when the budget check actually ran.
    expect(r.stderr).not.toMatch(/Module not found|Cannot find module/);
    expect(r.code).toBe(1);
  });

  test("names the over-cap part and its count (33 against cap 30)", () => {
    expect(r.combined).toContain("parts/intake");
    expect(r.combined).toMatch(/\b33\b/);
    expect(r.combined).toMatch(/\b30\b/);
  });

  test("does not blame the part that is within cap", () => {
    expect(r.combined).toContain("parts/intake"); // guard: the report must exist before it can be checked
    const bad = r.combined.split("\n").filter((l) => /over|exceed|FAIL/i.test(l));
    expect(bad.some((l) => l.includes("libs/money"))).toBe(false);
  });
});

describe("budget: total exceeded (every part within its own cap)", () => {
  // total-over/ has the same sources as ok/ (15 product lines) and budget.json total 10.
  const fx = join(FIXTURES, "total-over");
  const r = runBudget(fx);

  test("exits 1 when the total is over", () => {
    expect(r.stderr).not.toMatch(/Module not found|Cannot find module/);
    expect(r.code).toBe(1);
  });

  test("names the total and its count (15 against total 10)", () => {
    expect(r.combined).toMatch(/total/i);
    expect(r.combined).toMatch(/\b15\b/);
    expect(r.combined).toMatch(/\b10\b/);
  });
});
