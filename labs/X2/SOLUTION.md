# X2 solution (instructor only)

Reference files are in `labs/X2/reference/`. Copy them into place (learner picks Python or Java; both is fine):

| Reference file | Goes to |
|---|---|
| `reference/python.instructions.md` | `.github/instructions/python.instructions.md` |
| `reference/java.instructions.md` | `.github/instructions/java.instructions.md` |
| `reference/skills/run-and-explain-tests/SKILL.md` | `.github/skills/run-and-explain-tests/SKILL.md` |
| `reference/hooks/test-after-edit.json` | `.github/hooks/test-after-edit.json` |

(`labs/_reference/python.instructions.md` is the same Python file. `git apply -R labs/X2/start.patch` restores both instruction files.)

## Where each format is grounded (pinned docs)

- Instruction files: `corpus/vscode-docs/docs/agents/reference/custom-instructions-reference.md` (front matter, `applyTo`).
- Project skill: `.github/skills/<name>/SKILL.md`; `name` (lowercase, numbers, hyphens, equal to the folder name, max 64) and `description` (max 1024) required. Source: `corpus/vscode-docs/docs/agents/reference/agent-skills-reference.md`.
- Project hook: `.github/hooks/*.json`, `{ "version": 1, "hooks": { "postToolUse": [ { "type": "command", "bash": ..., "timeoutSec": ... } ] } }`, optional `matcher` regex on tool name (`edit`, `create`). Source: `corpus/github-docs/content/copilot/reference/hooks-reference.md` (sections "Hooks locations", "Command hooks", "postToolUse", "Matcher filtering"). The pinned VS Code `hooks-reference.md` is the legacy Local schema and defers to the GitHub reference for Copilot sessions. That GitHub reference documents Copilot CLI and the cloud agent; VS Code's own hooks page (`agent-customization/hooks.md`) is not pinned, so live firing in VS Code is an instructor demo. The check grades the file only.

## Plausible wrong fixes (each fails with a one-line message)

- `applyTo: "src/**/*.py"` (no such path): clause 1.
- `pytest src/` in the Python file, even in a prohibition, or a bare `mvn` in the Java file: clause 3.
- Front matter without the opening `---` (a code fence around the file): clause 1.
- No law ID: clause 4.
- Skill `name:` differs from the folder name, or no `description`: clause 5.
- Hook with `"preToolUse"`, invalid JSON, or a command that is not `./lab test`: clause 6.

Not graded: prose quality, length, whether Copilot or the learner wrote it, whether VS Code fires the hook.
