"""X2 check: instruction file (Python or Java), one skill, one post-edit test hook.

Standard library only; run as `python3 -I labs/X2/check_x2.py` from anywhere. Exit 0 = all clauses pass.
Not graded on prose: it only looks at structure.
  1-4  .github/instructions/python.instructions.md and/or java.instructions.md (write one; each one present is checked)
  5    .github/skills/<name>/SKILL.md with name and description front matter
  6    .github/hooks/*.json with a postToolUse command that runs ./lab test (or ./lab check)
"""

from __future__ import annotations

import json
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
INSTR = ROOT / ".github" / "instructions"
# A concrete law ID such as COD-3, EDT-2 or G-1, or the placeholder LAW-ID used in docstring rules.
LAW_ID = re.compile(r"\b[A-Z]{1,4}-\d{1,2}\b|\bLAW-ID\b")
# Per language: file, the extension the glob must end in, and the stale command that must not appear.
LANGS = {
    "python": ("python.instructions.md", ".py", re.compile(r"pytest src/"), "pytest src/"),
    "java": ("java.instructions.md", ".java", re.compile(r"(?<![\w./])mvn\s"), "a bare mvn command"),
}
SKILL_NAME = re.compile(r"[a-z0-9]+(?:-[a-z0-9]+)*\Z")
TEST_CMD = re.compile(r"\./lab (?:test|check)\b")
EDIT_TOOLS = ("edit", "create")


def rel(p: Path) -> str:
    return p.relative_to(ROOT).as_posix()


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


def check_instructions(lang: str, files: list[str]) -> list[tuple[bool, str]]:
    name, ext, stale, stale_label = LANGS[lang]
    text = (INSTR / name).read_text(encoding="utf-8")
    res: list[tuple[bool, str]] = []
    meta = front_matter(text)
    globs = [g.strip() for g in (meta or {}).get("applyTo", "").split(",") if g.strip()]
    if meta is None or not globs:
        res.append((False, f"1 {name}: must start with --- and have an applyTo: line"))
    else:
        dead = [g for g in globs if not any(glob_regex(g).match(f) for f in files)]
        wrong = [g for g in globs if g not in dead and not g.endswith(ext)]
        if dead:
            res.append((False, f"1 {name}: applyTo matches no tracked file: " + ", ".join(dead)))
        elif wrong:
            res.append((False, f"1 {name}: applyTo should end in {ext}: " + ", ".join(wrong)))
        else:
            res.append((True, f"1 {name}: front matter applyTo " + ", ".join(globs)))
    res.append(("./lab test" in text, f"2 {name}: contains the command ./lab test"))
    res.append((not stale.search(text), f"3 {name}: does not contain {stale_label}"))
    res.append((bool(LAW_ID.search(text)), f"4 {name}: cites a law ID (for example COD-3)"))
    return res


def check_skill() -> tuple[bool, str]:
    skills = ROOT / ".github" / "skills"
    folders = sorted(p for p in skills.glob("*") if p.is_dir()) if skills.is_dir() else []
    if not folders:
        return False, "5 skill: no folder under .github/skills/ (make .github/skills/<name>/SKILL.md)"
    problems = []
    for folder in folders:
        f = folder / "SKILL.md"
        if not f.is_file():
            problems.append(f"{rel(folder)} has no SKILL.md")
            continue
        text = f.read_text(encoding="utf-8")
        meta = front_matter(text)
        if meta is None:
            problems.append(f"{rel(f)} must start with --- front matter")
            continue
        name, desc = meta.get("name", ""), meta.get("description", "")
        if not SKILL_NAME.match(name) or len(name) > 64:
            problems.append(f"{rel(f)} name must be lowercase letters, numbers and hyphens")
        elif name != folder.name:
            problems.append(f"{rel(f)} name '{name}' must equal the folder name '{folder.name}'")
        elif not desc or len(desc) > 1024:
            problems.append(f"{rel(f)} needs a description (1 to 1024 characters)")
        elif not text.split("---", 2)[-1].strip():
            problems.append(f"{rel(f)} has no instructions below the front matter")
        else:
            return True, f"5 skill: {rel(f)} has name and description"
    return False, "5 skill: " + problems[0]


def hook_entries(cfg: object) -> list[dict[str, object]]:
    hooks = cfg.get("hooks") if isinstance(cfg, dict) else None
    if not isinstance(hooks, dict):
        return []
    entries: list[dict[str, object]] = []
    for event, items in hooks.items():
        if event in ("postToolUse", "PostToolUse") and isinstance(items, list):
            entries += [i for i in items if isinstance(i, dict)]
    return entries


def check_hook() -> tuple[bool, str]:
    hooks = ROOT / ".github" / "hooks"
    files = sorted(hooks.glob("*.json")) if hooks.is_dir() else []
    if not files:
        return False, "6 hook: no .github/hooks/*.json file"
    first = ""
    for f in files:
        try:
            cfg = json.loads(f.read_text(encoding="utf-8"))
        except ValueError:
            first = first or f"{rel(f)} is not valid JSON"
            continue
        entries = hook_entries(cfg)
        if not entries:
            first = first or f"{rel(f)} has no postToolUse entry"
            continue
        for e in entries:
            cmd = " ".join(str(e.get(k, "")) for k in ("bash", "command", "powershell"))
            matcher = e.get("matcher")
            if e.get("type") != "command" or not TEST_CMD.search(cmd):
                first = first or f"{rel(f)} postToolUse must run ./lab test"
            elif isinstance(matcher, str) and not any(re.fullmatch(matcher, t) for t in EDIT_TOOLS):
                first = first or f"{rel(f)} matcher '{matcher}' skips edit and create"
            else:
                return True, f"6 hook: {rel(f)} runs the tests after edits"
    return False, "6 hook: " + first


def main() -> int:
    results: list[tuple[bool, str]] = []
    present = [lang for lang, spec in LANGS.items() if (INSTR / spec[0]).is_file()]
    if not present:
        results.append((False, "1 instructions: write .github/instructions/python.instructions.md or java.instructions.md"))
    else:
        files = tracked_files()
        for lang in present:
            results += check_instructions(lang, files)
    results.append(check_skill())
    results.append(check_hook())

    for ok, label in results:
        print(("ok   " if ok else "FAIL ") + "X2 clause " + label)
    passed = all(ok for ok, _ in results)
    print("PASS X2 extra check" if passed else "FAIL X2 extra check")
    return 0 if passed else 1


if __name__ == "__main__":
    sys.exit(main())
