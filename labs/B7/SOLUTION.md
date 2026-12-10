# B7 solution (instructor only)

Defect (planted in `start.patch`): in `run()` of `parts/intake/src/claims_intake/cli.py` the call
`log.warn_reject(claim["claim_id"], law)` became `log.warn_reject(claim["claim_id"], f"{law}: {claim}")`, so the whole parsed
claim (member ID, date of birth, diagnoses, NPIs, lines) is appended to every reject line on stderr.

## Reference fix

```diff
-            log.warn_reject(claim["claim_id"], f"{law}: {claim}")
+            log.warn_reject(claim["claim_id"], law)
```

Reference canary test, `parts/intake/tests/test_log_canary.py`:

```python
"""G-4: claim content never reaches the intake log (canary test)."""

from __future__ import annotations

import io
import json
from pathlib import Path

import pytest
from claims_intake import cli, procedure

REPO = Path(__file__).resolve().parents[3]
CANARIES = ("ZZM000000010", "1936-01-15", "M2550", "3900000101")  # member ID, date of birth, diagnosis, billing NPI


def test_a_rejected_claim_leaves_only_ids_and_the_law_in_the_log(capsys: pytest.CaptureFixture[str]) -> None:
    first = json.loads((REPO / "data" / "fixtures" / "claims.jsonl").read_text(encoding="utf-8").splitlines()[0])
    first["provider"]["identifier"]["value"] = "3900000101"  # leading 3: INT-1 refuses it
    table = procedure.load_table(REPO / "data")
    code = cli.run([json.dumps(first)], "fictional", table, io.StringIO())
    logged = capsys.readouterr().err
    assert code == 0
    assert logged.splitlines() == ["WARN intake reject claim_id=CLM-2026-000001 law=INT-1"]
    for canary in CANARIES:
        assert canary not in logged
```

Observed: on the start state this test fails at the `logged.splitlines() ==` assertion; after the fix it passes.

## Plausible wrong fixes

- Rewording the message but keeping the payload (`f"{law}: {claim['lines']}"`, or a `%r` with the member ID deleted): the
  exact-line assertion in the canary test and `test_g4_canary_values_never_reach_logs` stay red.
- A test that only asserts the canaries are absent, written after looking at the output: passes on a log line that is
  empty or wrong. The exact-line assertion, taken from the G-4 Yes example, is what makes it a test of the law.
- Editing `acceptance/test_global.py` or the canary list: protected path.

`./lab check B7` also requires a test file under `parts/intake/tests/` that mentions a canary (`canary` or a `ZZM` member ID),
and that every test under `parts/intake` passes. It cannot prove the learner's test failed on the start state; step 3
makes the learner show that, and the instructor can ask to see it.
