"""X2 check: four structural clauses on .github/instructions/python.instructions.md.

Standard library only; run as `python3 -I labs/X2/check_x2.py` from anywhere. Exit 0 = all four pass.
Not graded on prose: it only looks at structure (front matter, glob, one command, one law ID).
"""

from __future__ import annotations

import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
TARGET = ROOT / ".github" / "instructions" / "python.instructions.md"
REL = TARGET.relative_to(ROOT).as_posix()
# A concrete law ID such as COD-3, EDT-2 or G-1, or the placeholder LAW-ID used in docstring rules.
LAW_ID = re.compile(r"\b[A-Z]{1,4}-\d{1,2}\b|\bLAW-ID\b")


def tracked_files() -> list[str]:
    try:
        out = subprocess.run(
            ["git", "-C", str(ROOT), "ls-files"], capture_output=True, text=True, check=True
        ).stdout
        files = [line for line in out.splitlines() if line]
        if files:
            return files
    except (OSError, subprocess.CalledProcessError):
        pass
    skip = {".venv", ".git", "target", "__pycache__"}
    return [
        p.relative_to(ROOT).as_posix()
        for p in ROOT.rglob("*")
        if p.is_file() and not skip & set(p.relative_to(ROOT).parts)
    ]


def glob_regex(glob: str) -> re.Pattern[str]:
    """Translate an instruction-file glob (`*`, `**`, `?`) to a regex over repo-relative paths."""
    out, i = "", 0
    while i < len(glob):
        if glob.startswith("**/", i):
            out += "(?:.*/)?"
            i += 3
        elif glob.startswith("**", i):
            out += ".*"
            i += 2
        elif glob[i] == "*":
            out += "[^/]*"
            i += 1
        elif glob[i] == "?":
            out += "[^/]"
            i += 1
        else:
            out += re.escape(glob[i])
            i += 1
    return re.compile(out + r"\Z")


def front_matter(text: str) -> dict[str, str] | None:
    lines = text.splitlines()
    if not lines or lines[0].strip() != "---":
        return None
    for end in range(1, len(lines)):
        if lines[end].strip() == "---":
            pairs = (ln.partition(":") for ln in lines[1:end] if ":" in ln)
            return {k.strip(): v.strip().strip("\"'") for k, _, v in pairs}
    return None


def main() -> int:
    if not TARGET.is_file():
        print(f"FAIL X2  {REL} does not exist (create it; see labs/X2/LAB.md steps 3 and 4)")
        return 1
    text = TARGET.read_text(encoding="utf-8")
    results: list[tuple[bool, str]] = []

    meta = front_matter(text)
    globs = [g.strip() for g in (meta or {}).get("applyTo", "").split(",") if g.strip()]
    if meta is None or not globs:
        results.append((False, "1 front matter: the file must start with --- and an applyTo: line"))
    else:
        files = tracked_files()
        dead = [g for g in globs if not any(glob_regex(g).match(f) for f in files)]
        if dead:
            results.append((False, "1 applyTo matches no tracked file: " + ", ".join(dead)))
        else:
            results.append((True, "1 front matter applyTo: " + ", ".join(globs)))

    results.append(
        ("./lab test" in text, "2 contains the command ./lab test")
    )
    results.append(("pytest src/" not in text, "3 does not contain pytest src/"))
    results.append((bool(LAW_ID.search(text)), "4 cites a law ID (for example COD-3)"))

    for ok, label in results:
        print(("ok   " if ok else "FAIL ") + "X2 clause " + label)
    passed = all(ok for ok, _ in results)
    print("PASS X2 extra check" if passed else "FAIL X2 extra check")
    return 0 if passed else 1


if __name__ == "__main__":
    sys.exit(main())
