"""CLI smoke test for parts/audit (ARCHITECTURE.md §4, §6; BUILD-PLAN.md §2 Wave 2 acceptance).

The claims-audit command runs on its fixture slice and exits 0. The slice is the two hand-written adjudicated examples,
contracts/examples/adjudicated-claim.01.json and adjudicated-claim.02.json: data/expected/adjudicated.jsonl is produced
in wave 3 and does not exist yet. Red now because the console script does not exist; that is an assertion, not an import.
"""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[3]
SLICE = [
    REPO / "contracts" / "examples" / "adjudicated-claim.01.json",
    REPO / "contracts" / "examples" / "adjudicated-claim.02.json",
]


def test_claims_audit_runs_on_fixture_slice_and_exits_zero() -> None:
    cli = Path(sys.executable).parent / "claims-audit"
    assert cli.is_file(), (
        "claims-audit console script does not exist yet (ARCHITECTURE.md §4); "
        "parts/audit/pyproject.toml declares no [project.scripts]"
    )
    stdin = "".join(path.read_text(encoding="utf-8") for path in SLICE)
    done = subprocess.run(
        [str(cli)], input=stdin.encode("utf-8"), capture_output=True, check=False
    )
    assert done.returncode == 0, (
        f"claims-audit exited {done.returncode}: {done.stderr.decode('utf-8', 'replace')[:300]}"
    )
    lines = done.stdout.decode("utf-8").splitlines()
    assert len(lines) == len(SLICE), (
        f"claims-audit wrote {len(lines)} records for {len(SLICE)} input records"
    )
