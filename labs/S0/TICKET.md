# S0: Set up the workstation

- **Request**: before any bug hunt, prove that this machine can build and test both languages, and that Copilot can
  answer questions about the laws from the files in this repository.
- **No defect is planted.** Nothing in the product changes in this lab.

## Evidence (a real run on the unmodified repository)

- `./lab doctor` prints `ok` for python, uv, java, wrapper and venv, then `doctor: all checks passed`.
- `./lab test` runs about 80 seconds on the reference machine and ends with `xlang: 16 of 16 examples byte-equal (python, java, file)`.
  The Python suites report `104 passed, 2 skipped` and `37 passed`.
