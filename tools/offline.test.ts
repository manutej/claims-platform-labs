// Acceptance test for tools/offline.ts (cell 0.3). RED cell: written before the CLI exists.
//
// Contract under test (dry-run only; nothing is executed or networked here):
//   bun tools/offline.ts --root <dir> --dry-run
//   prints the commands it will run with networking disabled (must include `./lab test`),
//   and the environment it sets: HTTPS_PROXY and HTTP_PROXY pointing at an unreachable
//   loopback address (for example http://127.0.0.1:9), UV_OFFLINE=1, and Maven run with -o.
//
// Each test spawns the CLI and asserts on exit code and stdout, so a missing tools/offline.ts
// fails as an assertion (exit code mismatch), not as a collection error.

import { describe, expect, test } from "bun:test";
import { resolve } from "node:path";

const TOOLS = import.meta.dir;
const REPO = resolve(TOOLS, "..");

const proc = Bun.spawnSync(["bun", "tools/offline.ts", "--root", REPO, "--dry-run"], {
  cwd: REPO,
  stdout: "pipe",
  stderr: "pipe",
});
const exitCode = proc.exitCode;
const out = proc.stdout.toString();
const err = proc.stderr.toString();

// Value of NAME=value as printed (optionally prefixed by `export `); undefined if absent.
function envValue(text: string, name: string): string | undefined {
  const m = new RegExp(`(?:^|[\\s;])(?:export\\s+)?${name}=(\\S+)`, "m").exec(text);
  return m?.[1];
}

describe("offline dry-run: exit and commands", () => {
  test("exits 0 in dry-run mode", () => {
    expect(exitCode, `stderr: ${err}`).toBe(0);
  });

  test("prints ./lab test among the commands it will run", () => {
    expect(out).toContain("./lab test");
  });
});

describe("offline dry-run: proxy environment", () => {
  test("sets HTTPS_PROXY to an unreachable loopback address", () => {
    const v = envValue(out, "HTTPS_PROXY");
    expect(v, "HTTPS_PROXY not printed").toBeDefined();
    const host = new URL(v as string).hostname;
    expect(host).toBe("127.0.0.1");
  });

  test("sets HTTP_PROXY to an unreachable loopback address", () => {
    const v = envValue(out, "HTTP_PROXY");
    expect(v, "HTTP_PROXY not printed").toBeDefined();
    const host = new URL(v as string).hostname;
    expect(host).toBe("127.0.0.1");
  });

  test("sets UV_OFFLINE=1", () => {
    expect(envValue(out, "UV_OFFLINE")).toBe("1");
  });
});

describe("offline dry-run: Maven runs offline", () => {
  test("the Maven invocation is passed -o", () => {
    const mvnLines = out.split("\n").filter((l) => /\bmvnw?\b/.test(l));
    expect(mvnLines.length, "no Maven command printed").toBeGreaterThan(0);
    expect(mvnLines.some((l) => l.split(/\s+/).includes("-o"))).toBe(true);
  });
});
