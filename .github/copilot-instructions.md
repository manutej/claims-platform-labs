# Claims platform: how to answer

The rules and commands are in `AGENTS.md` at the repository root. Language and data rules are in
`.github/instructions/`.

- Check every change with `./lab test`, then `./lab check <ID>` for the lab you are on.
- In any answer about behaviour, name the law ID and quote the law from `spec/ONTOLOGY.md`, with the file path.
- Answer from files in this repository. If the answer is not in the repository, say so.
- Propose the smallest change that fixes the law: one function and one test.
- Show the diff before you apply it. Do not edit tests, `contracts/`, `data/` or `acceptance/` to make a check pass.
- Answers vary from run to run. The check (`./lab check <ID>`) decides, not the answer.
