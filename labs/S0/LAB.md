# S0: Set up, then ask three domain questions

**Goal**: show that the machine is ready (`./lab doctor`, `./lab test`) and that Copilot answers from the repository's law text, not from memory.
**Time box**: 15 minutes. **Copilot requests**: 3 (one per question; every prompt is also exact paste text; you can finish the lab by reading the quotes below).
**Laws**: G-2, G-6 and CON-3 in [`spec/ONTOLOGY.md`](../../spec/ONTOLOGY.md).

## 0. Set up (no Copilot)

1. Open a terminal in the repository root.
2. Run the doctor. Every line must start with `ok`:

```sh
time ./lab doctor
```

3. If a line starts with `FAIL`, run the install command it prints, then run `./lab doctor` again. If `.venv` is missing: `./lab setup` (needs the network once).

## 1. Read

1. Run all tests, offline. It takes about 1.5 to 3 minutes and must end green:

```sh
time ./lab test
```

2. Open `spec/ONTOLOGY.md` and find the three headings `### G-2`, `### G-6` and `### CON-3`. Read only their **Law** lines.

## 2. Ask (Copilot, Ask mode, three requests)

Open Copilot Chat, choose **Ask** mode, attach `spec/ONTOLOGY.md` (drag it into the chat, or type `#file:spec/ONTOLOGY.md`). Send each prompt as a separate message.

**Question 1**

```text
In #file:spec/ONTOLOGY.md read the heading "### G-2". What is the Law? Quote its first two sentences exactly, with no changes, and say which function is the only rounding point.
```

Expected answer, quoting the file: "every amount is a whole number of cents in a field named `*_cents`. No float or double ever holds an amount." and "The only rounding point is `Money.pct(cents, bps)`, which rounds half up."

**Question 2**

```text
In #file:spec/ONTOLOGY.md read the heading "### G-6". What does every refusal carry, and what must be true of record counts for every stage? Quote the law lines exactly.
```

Expected answer, quoting the file: "each rejected claim and denied line carries the ID of the law that caused it and one reason code from `data/plan/reason_codes.csv`" and "For every stage, records in = records out + records in `rejects.jsonl`."

**Question 3**

```text
In #file:spec/ONTOLOGY.md read the heading "### CON-3". What may a stage add to a record, and what may it never change? Quote the law line exactly.
```

Expected answer, quoting the file: "a stage adds exactly one top-level section (`coding`, `edits`, `adjudication`, `audit`) and leaves every earlier section byte-identical."

**Compare**: for each question, open the heading in `spec/ONTOLOGY.md` and check the quote word for word. A paraphrase is not a quote. If Copilot's quote differs from the file, the file wins; tell Copilot "quote it exactly" once.

## 3. Check

```sh
./lab check S0
```

Expected: `PASS S0`. This runs `./lab doctor` and the intake smoke test. It does not read your chat answers; the quotes above are your own check.

## If you get stuck

- `uv` or JDK 21 missing: `./lab doctor` prints the exact install line. Run it, open a new terminal, run `./lab doctor` again.
- `./lab test` fails on a clean tree: run `git status`. If a file shows as changed that you did not touch, `git checkout -- <file>`, then run again.
- Copilot is out of requests or unavailable: skip step 2 and read the three **Law** lines in the file. The lab is complete when `./lab check S0` prints `PASS S0`.

## Known failure and fix

Copilot may answer from general knowledge ("round half to even", "log the claim for audit") instead of from the file. Ask again with the heading name and the words "quote exactly"; the attached file must be named in the prompt (`#file:spec/ONTOLOGY.md`).

## Early finisher

Ask Copilot which laws compose at the seam between coding and edits (S-2), with the same "quote exactly" instruction, and find the `S-2` row in the section "S. Seam laws" of the file to check it.
