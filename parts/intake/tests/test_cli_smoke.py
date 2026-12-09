"""CLI smoke test for intake: the part's CLI runs on the 236 fixture claims (spec/ARCHITECTURE.md §4, R-1).

Red until the console script exists. The oracle is DATA.md §4 (9 intake rejects: 3 INT-1, 2 INT-2, 4 INT-3) and
WAVE2-RULINGS R-39 (a clean exit alone passes an empty program). Intake reads its tables from --reference data (R-7).
"""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[3]
FIXTURE = REPO / "data" / "fixtures" / "claims.jsonl"
REFERENCE = REPO / "data"
CLI = Path(sys.executable).with_name("claims-intake")


def test_cli_runs_on_fixture_slice_and_exits_zero(tmp_path: Path) -> None:
    assert CLI.exists(), f"{CLI.name} is not installed in the workspace venv yet (no console script in parts/intake)"
    rejects = tmp_path / "rejects.jsonl"
    with FIXTURE.open("rb") as stdin:
        proc = subprocess.run(
            [str(CLI), "--profile", "fictional", "--reference", str(REFERENCE), "--rejects", str(rejects)],
            stdin=stdin,
            capture_output=True,
            check=False,
        )
    assert proc.returncode == 0, f"{CLI.name} exited {proc.returncode}: {proc.stderr.decode('utf-8', 'replace')}"

    # DATA.md §4: 236 in; 227 out; 9 rejects. R-39 asks for these counts, not only the exit code.
    out_lines = [line for line in proc.stdout.decode("utf-8").splitlines() if line.strip()]
    reject_lines = [line for line in rejects.read_text(encoding="utf-8").splitlines() if line.strip()]
    assert len(out_lines) == 227, f"expected 227 accepted claims on stdout, got {len(out_lines)}"
    assert len(reject_lines) == 9, f"expected 9 intake rejects, got {len(reject_lines)}"
    assert len(out_lines) + len(reject_lines) == 236, "G-6: records in must equal records out plus rejects"
