# Labs

Seventeen labs. Each is a folder `labs/<ID>/` with a guide (`LAB.md`) and a ticket (`TICKET.md`).
Start one with `./lab start <ID>`. You are done when `./lab check <ID>` prints `PASS <ID>`.

## Index

| ID | Title | Minutes | Set |
|---|---|---:|---|
| S0 | Set up, then ask three domain questions | 15 | core |
| B1 | Fracture claims rejected | 30 | core |
| F1 | Support the FY2027 ICD-10-CM release | 60 | core |
| B2 | September resubmissions rejected | 35 | core |
| B3 | Two runs of one file disagree | 30 | core |
| B7 | Claim content in the intake log | 25 | core |
| B8 | Paid on never-bypass pairs | 35 | core |
| G1 | Review an agent-built appeals service against its laws | 45 | pool |
| X2 | Set your team's standards | 40 | core |
| X1 | One lint, type and ownership policy | 40 | full set |
| B4 | Header code accepted | 20 | pool |
| B5 | 17-year-olds fail the age edit | 25 | pool |
| B6 | Second side rejected as duplicate | 25 | pool |
| B9 | Zero-limit service paid | 20 | pool |
| B10 | Units split across lines | 30 | pool |
| B11 | Last-day claims denied | 20 | pool |
| B12 | Control total off by cents | 30 | pool |

Core labs are the class day. Pool labs are for early finishers and for a second pass. Times are design targets.

## The method: Read, Ask, Change, Check

Every lab has the same four steps, so you learn the method once.

1. **Read** the ticket (`labs/<ID>/TICKET.md`) and the evidence it quotes.
2. **Ask** Copilot about the law the ticket names. The laws are in `spec/ONTOLOGY.md`. You do not need to study the domain first.
3. **Change** the one function the law lives in. Keep the change small.
4. **Check** with `./lab check <ID>`, then read your own diff before you keep it.

Commands: `./lab start <ID>` (new branch; `--stash` if you have uncommitted work), `./lab test` (everything),
`./lab check <ID>` (this lab), `./lab solution <ID>` (instructor answer; ask first).

## Copilot Free

- Copilot Free has a small monthly quota of chat and agent requests. Each lab is planned for about 3 of them. Inline completions are plentiful.
- Every Copilot prompt in a guide has exact paste text. The three helpers (explain-law, law-test, law-keeper) are also in `labs/COPILOT-PASTE.md`.
- If a feature is missing from your VS Code, or the quota is spent, paste the text, or do the step by hand. Nothing is blocked.
- The check never depends on Copilot. It is deterministic: the same tree gives the same PASS or FAIL every time.
- Copilot may be wrong, and its answers differ from run to run. The check decides, not the answer.
