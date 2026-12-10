"""CLI smoke test for parts/audit (ARCHITECTURE.md §4, §6; spec/WAVE2-RULINGS.md R-1, R-32, R-33).

`claims-audit --plan data/plan` runs on its fixture slice, exits 0, and writes two records. The slice is the two
hand-written adjudicated examples, contracts/examples/adjudicated-claim.01.json and adjudicated-claim.02.json.
Oracles (R-33, R-39): the first output record equals contracts/examples/audited-claim.01.json; the second has
audit.findings == [] (the golden audited-claim.02.json finding needs claims 186 and 236, which are not in the slice).
Red now because the console script does not exist; that is an assertion, not an import.
"""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[3]
EXAMPLES = REPO / "contracts" / "examples"
SLICE = [EXAMPLES / "adjudicated-claim.01.json", EXAMPLES / "adjudicated-claim.02.json"]
GOLDEN_FIRST = EXAMPLES / "audited-claim.01.json"


def test_claims_audit_runs_on_fixture_slice_and_exits_zero() -> None:
    cli = Path(sys.executable).parent / "claims-audit"
    assert cli.is_file(), (
        "claims-audit console script does not exist yet (ARCHITECTURE.md §4); "
        "parts/audit/pyproject.toml declares no [project.scripts]"
    )
    stdin = "".join(path.read_text(encoding="utf-8") for path in SLICE)
    done = subprocess.run(
        [str(cli), "--plan", str(REPO / "data" / "plan")],
        input=stdin.encode("utf-8"),
        capture_output=True,
        check=False,
    )
    assert done.returncode == 0, (
        f"claims-audit exited {done.returncode}: {done.stderr.decode('utf-8', 'replace')[:300]}"
    )
    lines = [line for line in done.stdout.decode("utf-8").splitlines() if line.strip()]
    assert len(lines) == len(SLICE), (
        f"claims-audit wrote {len(lines)} records for {len(SLICE)} input records"
    )
    first = json.loads(lines[0])
    golden = json.loads(GOLDEN_FIRST.read_text(encoding="utf-8"))
    assert first == golden, (
        "claims-audit output for adjudicated-claim.01 differs from audited-claim.01.json (R-33)"
    )
    second = json.loads(lines[1])
    assert second["audit"]["findings"] == [], (
        "claims-audit: second record should carry no findings in this slice (R-33)"
    )
