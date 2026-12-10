// Offline proof (cell 0.3; ARCHITECTURE.md section 9).
//   bun tools/offline.ts --root <dir> [--dry-run]
// Runs `./lab test` with networking made unreachable (loopback proxies, UV_OFFLINE=1,
// Maven -o). --dry-run prints the commands and environment instead of running them.
import { resolve } from "node:path";

const OFFLINE_ENV: Record<string, string> = {
  HTTPS_PROXY: "http://127.0.0.1:9",
  HTTP_PROXY: "http://127.0.0.1:9",
  https_proxy: "http://127.0.0.1:9",
  http_proxy: "http://127.0.0.1:9",
  NO_PROXY: "",
  no_proxy: "",
  UV_OFFLINE: "1",
  MAVEN_ARGS: "-o",
};

// Each command is run through `sh -c` from the root, so the printed text is the executed text.
const COMMANDS: string[] = ["./lab test", "./mvnw -o -q verify"];

function parseArgs(argv: string[]): { root: string; dry: boolean } {
  const i = argv.indexOf("--root");
  const value = i >= 0 ? argv[i + 1] : undefined;
  if (i >= 0 && value === undefined) {
    console.error("offline: --root needs a directory");
    process.exit(2);
  }
  return { root: resolve(value ?? process.cwd()), dry: argv.includes("--dry-run") };
}

function main(): void {
  const { root, dry } = parseArgs(process.argv.slice(2));
  if (dry) {
    console.log(`# root: ${root}`);
    console.log("# environment:");
    for (const [k, v] of Object.entries(OFFLINE_ENV)) console.log(`export ${k}=${v === "" ? "''" : v}`);
    console.log("# commands:");
    for (const c of COMMANDS) console.log(c);
    process.exit(0);
  }
  const env: Record<string, string | undefined> = { ...process.env, ...OFFLINE_ENV };
  for (const c of COMMANDS) {
    console.log(`+ ${c}`);
    const p = Bun.spawnSync(["sh", "-c", c], { cwd: root, env, stdout: "inherit", stderr: "inherit" });
    if (p.exitCode !== 0) process.exit(p.exitCode ?? 1);
  }
  process.exit(0);
}

main();
