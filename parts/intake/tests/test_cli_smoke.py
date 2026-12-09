"""CLI smoke test for intake: the part's CLI runs on the fixture claims and exits 0 (spec/ARCHITECTURE.md §4).

Red until the console script exists. The command line is the one in ARCHITECTURE.md §4; the fixture is the committed
batch of 236 claims (spec/DATA.md §4). Refusals go to the rejects file, so a clean exit is the expected result.
"""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[3]
FIXTURE = REPO / "data" / "fixtures" / "claims.jsonl"
CLI = Path(sys.executable).with_name("claims-intake")


def test_cli_runs_on_fixture_slice_and_exits_zero(tmp_path: Path) -> None:
    assert CLI.exists(), f"{CLI.name} is not installed in the workspace venv yet (no console script in parts/intake)"
    rejects = tmp_path / "rejects.jsonl"
    with FIXTURE.open("rb") as stdin:
        proc = subprocess.run(
            [str(CLI), "--profile", "fictional", "--rejects", str(rejects)],
            stdin=stdin,
            capture_output=True,
            check=False,
        )
    assert proc.returncode == 0, f"{CLI.name} exited {proc.returncode}: {proc.stderr.decode('utf-8', 'replace')}"
