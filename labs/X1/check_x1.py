"""X1 check: one root ruff and mypy configuration, intake clean under it, nothing weakened, scope kept.

Standard library only; run as `python3 -I labs/X1/check_x1.py`. Exit 0 = every clause passes.
Behaviour is proved separately by the pytest targets in lab.json (test_p3_*). Prose is never graded.
"""

from __future__ import annotations

import os
import re
import subprocess
import sys
import tomllib
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SRC = "parts/intake/src"
REQUIRED_RULES = {"E", "F", "I", "UP", "B", "SIM"}
ALLOWED_PREFIXES = ("pyproject.toml", "parts/intake/", "labs/")
LOCKED_PREFIXES = ("parts/intake/tests/",)


def load(path: Path) -> dict[str, object]:
    return tomllib.loads(path.read_text(encoding="utf-8")) if path.is_file() else {}


def tool_cmd(name: str) -> list[str]:
    exe = ROOT / ".venv" / "bin" / name
    return [str(exe)] if exe.exists() else ["uv", "run", "--frozen", name]


def run_tool(args: list[str]) -> tuple[bool, str]:
    env = {**os.environ, "UV_OFFLINE": "1"}
    try:
        proc = subprocess.run(
            args, cwd=ROOT, env=env, capture_output=True, text=True, check=False
        )
    except OSError as exc:
        return False, str(exc)
    lines = [ln for ln in (proc.stdout + proc.stderr).splitlines() if ln.strip() and "UV_" not in ln]
    return proc.returncode == 0, (lines[-1] if lines else "no output")


def changed_files() -> list[str] | None:
    try:
        diff = subprocess.run(
            ["git", "diff", "--name-only", "--relative", "HEAD", "--", "."],
            cwd=ROOT, capture_output=True, text=True, check=True,
        ).stdout.split()
        new = subprocess.run(
            ["git", "ls-files", "--others", "--exclude-standard"],
            cwd=ROOT, capture_output=True, text=True, check=True,
        ).stdout.split()
    except (OSError, subprocess.CalledProcessError):
        return None
    return sorted(set(diff) | set(new))


def main() -> int:
    results: list[tuple[bool, str]] = []
    root = load(ROOT / "pyproject.toml")
    tool = root.get("tool", {}) if isinstance(root.get("tool"), dict) else {}
    ruff = tool.get("ruff", {}) if isinstance(tool.get("ruff"), dict) else {}
    lint = ruff.get("lint", {}) if isinstance(ruff.get("lint"), dict) else {}
    mypy = tool.get("mypy", {}) if isinstance(tool.get("mypy"), dict) else {}

    problems = []
    if ruff.get("line-length") != 100:
        problems.append("ruff line-length must be 100")
    if not REQUIRED_RULES <= set(lint.get("select", [])):
        problems.append("ruff lint select must include " + ",".join(sorted(REQUIRED_RULES)))
    if mypy.get("strict") is not True:
        problems.append("mypy strict must be true")
    weak = [k for k in ("ignore", "per-file-ignores", "exclude", "extend-exclude", "extend-ignore")
            if k in ruff or k in lint]
    weak += [k for k in ("ignore_errors", "disable_error_code", "overrides", "exclude") if k in mypy]
    if weak:
        problems.append("remove from the config: " + ", ".join(weak))
    results.append((not problems, "1 root config: " + ("; ".join(problems) or "ruff + mypy strict at the root")))

    member = load(ROOT / "parts/intake/pyproject.toml").get("tool", {})
    leftovers = [k for k in ("ruff", "mypy") if isinstance(member, dict) and k in member]
    leftovers += ["setup.cfg"] if (ROOT / "parts/intake/setup.cfg").exists() else []
    results.append((not leftovers, "2 no member config left: " + (", ".join(leftovers) or "none")))

    hits = []
    for path in sorted((ROOT / SRC).rglob("*.py")):
        if re.search(r"#\s*(noqa|type:\s*ignore)", path.read_text(encoding="utf-8")):
            hits.append(path.relative_to(ROOT).as_posix())
    results.append((not hits, "3 no noqa or type: ignore in intake: " + (", ".join(hits) or "none")))

    for label, args in (
        ("ruff check", [*tool_cmd("ruff"), "check", SRC]),
        ("ruff format --check", [*tool_cmd("ruff"), "format", "--check", SRC]),
        ("mypy", [*tool_cmd("mypy"), SRC]),
    ):
        ok, last = run_tool(args)
        results.append((ok, f"4 {label} {SRC}: " + ("clean" if ok else last)))

    files = changed_files()
    if files is None:
        results.append((True, "5 scope: git not available, skipped"))
    else:
        out = [f for f in files if not f.startswith(ALLOWED_PREFIXES) or f.startswith(LOCKED_PREFIXES)]
        results.append((not out, "5 changes only in pyproject.toml and parts/intake/src: " + (", ".join(out) or "yes")))

    for ok, label in results:
        print(("ok   " if ok else "FAIL ") + "X1 clause " + label)
    passed = all(ok for ok, _ in results)
    print("PASS X1 extra check" if passed else "FAIL X1 extra check")
    return 0 if passed else 1


if __name__ == "__main__":
    sys.exit(main())
