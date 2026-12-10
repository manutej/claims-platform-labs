# S0 solution (instructor only)

No defect. The lab is done when `./lab doctor` and `./lab test` are green on the learner's machine and `./lab check S0` prints `PASS S0`.

Expected quotes (checked word for word against `spec/ONTOLOGY.md`):

- G-2: "every amount is a whole number of cents in a field named `*_cents`. No float or double ever holds an amount." / "The only rounding point is `Money.pct(cents, bps)`, which rounds half up."
- G-6: "each rejected claim and denied line carries the ID of the law that caused it and one reason code from `data/plan/reason_codes.csv`" / "For every stage, records in = records out + records in `rejects.jsonl`."
- CON-3: "a stage adds exactly one top-level section (`coding`, `edits`, `adjudication`, `audit`) and leaves every earlier section byte-identical."

Known class failure: `uv` or JDK 21 missing; `./lab doctor` prints the install line.
