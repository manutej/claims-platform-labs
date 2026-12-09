# Claims platform

A small polyglot claims pipeline (Python 3.12, Java 21) used as the subject of the PT1021 labs.
Everything is fictional data. See `spec/` for the build design (build team only).

## Data at a glance

The data in `data/plan/` and `data/fixtures/` is fictional. To see what each kind of claim is for, read
`data/plan/scenario_stories.csv`: one plain sentence per scenario.

## Commands

Needs Python 3.12+, uv, a JDK 21 and a POSIX shell (Linux, macOS, Codespaces, or Git Bash on Windows).
On Windows use `lab.cmd` in place of `./lab`.

| Command | What it does |
|---|---|
| `./lab setup` | Install everything (the only step that needs the network), then run doctor |
| `./lab doctor` | Check Python, uv, Java 21, the Maven wrapper and the venv; one-line fix per failure |
| `./lab test` | Run every test, offline |
| `./lab run <part>` | Run a part or the pipeline (arrives with the parts) |
| `./lab check <ID>` | Check one exercise (arrives with the exercises) |
| `./lab catchup <ID>` | Jump to an exercise's start state (arrives with the exercises) |
| `./lab solution <ID>` | Show an exercise's reference solution (arrives with the exercises) |
| `./lab budget` | Line-count budget (needs bun) |

Tests of `lab` itself: `sh tests/lab/test_lab.sh`.
