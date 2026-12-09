"""Whole-pipeline acceptance: G-2 (Python half), G-6, P-1, P-2, P-3 (spec/ONTOLOGY.md §G and §P).

Black box. The pipeline is five stage CLIs chained through stdin and stdout (spec/WAVE2-RULINGS.md R-1):
  claims-intake -> claims-coding -> EditsCli -> AdjudicationCli -> claims-audit
Intake and coding write their refusals to one --rejects file; each record there names its stage, its law and its
reason code. Nothing here imports product code.

TODO(green cell, cell 3.7): `./lab run pipeline` (and `./lab run <stage>`, W3-5 item 2) must exist once green. Until
then `_run` calls each stage's CLI directly. When `./lab run pipeline` exists, replace `_run` with a call to it; no
expected value in this file changes. This file must not depend on `./lab run` before then.

Expected values come from the law text and from the committed goldens in data/expected/, which the green cell
generates (spec/BUILD-PLAN.md wave 3, cell 3.7). A missing golden fails with an assertion that names the file.

Clock: P-3's forced-date leg runs the Python stages under RUNNER (the same shim as acceptance/test_global.py) with
LAB_FORCED_DATE=2031-01-01. The Java stages are not run under a clock: they read none (G-1's source scan, W3-4). A stage
that reads the clock changes its output under the forced date, and the replay fails.
"""

from __future__ import annotations

import csv
import json
import os
import re
import shutil
import subprocess
import sys
from collections import Counter
from collections.abc import Iterable
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import pytest

REPO = Path(__file__).resolve().parent.parent
DATA = REPO / "data"
PLAN = DATA / "plan"
BATCH = DATA / "fixtures" / "claims.jsonl"
EXPECTED = DATA / "expected"
COUNTS = EXPECTED / "counts.json"
CONTROL = EXPECTED / "control-totals.json"
PIPELINE = EXPECTED / "pipeline.jsonl"
REASON_CODES = PLAN / "reason_codes.csv"
VENV_BIN = Path(sys.executable).parent
FORCED_DATE = "2031-01-01"

# Laws that can refuse a claim, deny a line or raise an audit finding (ONTOLOGY.md INT, COD, EDT, ADJ, AUD).
LAW_IDS = frozenset(
    {
        "INT-1",
        "INT-2",
        "INT-3",
        "COD-1",
        "COD-2",
        "COD-3",
        "COD-4",
        "COD-5",
        "EDT-1",
        "EDT-2",
        "EDT-3",
        "ADJ-1",
        "ADJ-2",
        "ADJ-3",
        "ADJ-4",
        "AUD-1",
        "AUD-2",
    }
)
RULE = re.compile(
    r"[a-z]+(-[a-z]+)*"
)  # audited-claim.schema.json: a finding's rule name
STAGE_LAW_PREFIX = {"intake": "INT-", "coding": "COD-"}
STAGES = ("intake", "coding", "edits", "adjudication", "audit")

# Same shim as RUNNER in acceptance/test_global.py (G-1). Keep the two identical.
RUNNER = """
import datetime as _dt, importlib, os, sys, time as _time
_forced = os.environ.get("LAB_FORCED_DATE")
if _forced:
    _day = _dt.date.fromisoformat(_forced)
    class _FrozenDate(_dt.date):
        @classmethod
        def today(cls):
            return cls(_day.year, _day.month, _day.day)
    class _FrozenDatetime(_dt.datetime):
        @classmethod
        def now(cls, tz=None):
            return cls(_day.year, _day.month, _day.day, 12, tzinfo=tz)
        @classmethod
        def utcnow(cls):
            return cls(_day.year, _day.month, _day.day, 12)
    _dt.date = _FrozenDate
    _dt.datetime = _FrozenDatetime
    _time.time = lambda: _dt.datetime(_day.year, _day.month, _day.day, 12, tzinfo=_dt.timezone.utc).timestamp()
sys.exit(importlib.import_module(sys.argv[1]).main(sys.argv[2:]))
"""


class _DecimalAmount(Exception):
    """Raised by the JSON parser when a number is written with a point or exponent (G-2)."""


def _no_decimal(text: str) -> None:
    raise _DecimalAmount(text)


def _rel(path: Path) -> str:
    return path.relative_to(REPO).as_posix()


def _nonblank(text: str) -> list[str]:
    return [line for line in text.splitlines() if line.strip()]


def _parse(text: str, stage: str) -> list[dict[str, Any]]:
    records: list[dict[str, Any]] = []
    for number, line in enumerate(_nonblank(text), start=1):
        try:
            records.append(json.loads(line, parse_float=_no_decimal))
        except _DecimalAmount:
            pytest.fail(
                f"G-2: {stage} output line {number} holds a decimal number; amounts must be integer cents"
            )
    return records


def _reason_codes() -> frozenset[str]:
    with REASON_CODES.open(encoding="utf-8", newline="") as handle:
        rows = csv.DictReader(line for line in handle if not line.startswith("#"))
        return frozenset(row["code"] for row in rows)


def _batch_text() -> str:
    return BATCH.read_text(encoding="utf-8")


def _batch_dos(line: str) -> str:
    # The input is FHIR-shaped (contracts/claim-input.schema.json); the earliest line service date is the claim DOS.
    return str(min(item["servicedDate"] for item in json.loads(line)["item"]))


def _sorted_lines(lines: Iterable[str], key: Any, *, reverse: bool = False) -> str:
    return "".join(line + "\n" for line in sorted(lines, key=key, reverse=reverse))


def _java_classpath() -> str:
    classes = [
        REPO / "parts/edits/target/classes",
        REPO / "parts/adjudication/target/classes",
        REPO / "libs/contract-java/target/classes",
    ]
    deps = REPO / "libs/contract-java/target/xlang.cp"
    if not deps.exists():
        pytest.fail(
            f"the Java stages have no classpath file {_rel(deps)}; run ./lab setup (offline Maven build)"
        )
    return ":".join([*map(str, classes), deps.read_text(encoding="utf-8").strip()])


def _build_java() -> None:
    # Compile the two Java stages offline so the replay never runs stale classes (the lab's `./mvnw -o`).
    for argv in (
        [
            "./mvnw",
            "-o",
            "-q",
            "-pl",
            "parts/edits,parts/adjudication",
            "-am",
            "compile",
        ],
        [
            "./mvnw",
            "-o",
            "-q",
            "-pl",
            "libs/contract-java",
            "dependency:build-classpath",
            "-Dmdep.outputFile=target/xlang.cp",
        ],
    ):
        done = subprocess.run(
            argv, cwd=REPO, capture_output=True, text=True, check=False
        )
        if done.returncode != 0:
            pytest.fail(
                f"the Java stages did not build offline ({' '.join(argv[-1:])}); run ./lab setup"
            )


@dataclass(frozen=True)
class Run:
    batch: str  # the input text, in the order it was given to intake
    claim: str  # intake output
    coded: str  # coding output
    edited: str  # edits output
    adjudicated: str  # adjudication output
    audited: str  # audit output
    rejects: str  # intake and coding refusals, one record per line


def _stage(
    name: str, argv: list[str], stdin: str, env: dict[str, str] | None = None
) -> str:
    try:
        done = subprocess.run(
            argv,
            input=stdin,
            capture_output=True,
            text=True,
            encoding="utf-8",
            cwd=REPO,
            env=env,
            check=False,
        )
    except FileNotFoundError:
        pytest.fail(f"stage {name} is not installed: {argv[0]} does not exist")
    if done.returncode != 0:
        pytest.fail(
            f"stage {name} exited {done.returncode}; stderr starts: {done.stderr[:300]!r}"
        )
    return done.stdout


def _python_stage(
    name: str, module: str, script: str, args: list[str], stdin: str, forced: bool
) -> str:
    """A Python stage: its console script normally; under RUNNER at FORCED_DATE for the forced leg."""
    env = {key: value for key, value in os.environ.items() if key != "LAB_FORCED_DATE"}
    if forced:
        env["LAB_FORCED_DATE"] = FORCED_DATE
        return _stage(name, [sys.executable, "-c", RUNNER, module, *args], stdin, env)
    return _stage(name, [str(VENV_BIN / script), *args], stdin, env)


def _run(batch: str, workdir: Path, *, forced: bool = False) -> Run:
    rejects = workdir / "rejects.jsonl"
    rejects.touch()
    java = shutil.which("java") or "java"
    cp = _java_classpath()
    claim = _python_stage(
        "intake",
        "claims_intake.cli",
        "claims-intake",
        [
            "--profile",
            "fictional",
            "--reference",
            str(DATA),
            "--rejects",
            str(rejects),
        ],
        batch,
        forced,
    )
    coded = _python_stage(
        "coding",
        "claims_coding.cli",
        "claims-coding",
        ["--reference", str(DATA), "--rejects", str(rejects)],
        claim,
        forced,
    )
    edited = _stage(
        "edits",
        [java, "-cp", cp, "lab.claims.edits.EditsCli", "--plan", str(PLAN)],
        coded,
    )
    adjudicated = _stage(
        "adjudication",
        [
            java,
            "-cp",
            cp,
            "lab.claims.adjudication.AdjudicationCli",
            "--plan",
            str(PLAN),
        ],
        edited,
    )
    audited = _python_stage(
        "audit",
        "claims_audit.cli",
        "claims-audit",
        ["--plan", str(PLAN)],
        adjudicated,
        forced,
    )
    return Run(
        batch,
        claim,
        coded,
        edited,
        adjudicated,
        audited,
        rejects.read_text(encoding="utf-8"),
    )


def _batch_ids(batch: str) -> list[str]:
    return [json.loads(line)["id"] for line in _nonblank(batch)]


def _ids(text: str) -> list[str]:
    return [record["claim_id"] for record in _parse(text, "stage")]


def _rejects(run: Run) -> list[dict[str, Any]]:
    return _parse(run.rejects, "rejects")


@pytest.fixture(scope="session")
def java_built() -> None:
    _build_java()


@pytest.fixture(scope="session")
def default_run(tmp_path_factory: pytest.TempPathFactory, java_built: None) -> Run:
    return _run(_batch_text(), tmp_path_factory.mktemp("default"))


# ---------------------------------------------------------------------------------------------------------------
# P-1: conservation per stage (G-6 over all stages)
# ---------------------------------------------------------------------------------------------------------------


def _assert_conserved(
    stage: str, in_ids: list[str], out_ids: list[str], refused_ids: list[str]
) -> None:
    expected = Counter(in_ids)
    actual = Counter(out_ids) + Counter(refused_ids)
    if expected != actual:
        dropped = sorted((expected - actual).elements())
        added = sorted((actual - expected).elements())
        pytest.fail(
            f"P-1 {stage}: {len(in_ids)} in, {len(out_ids)} out, {len(refused_ids)} refused; "
            f"not accounted for: {dropped[:5]}; counted twice or from nowhere: {added[:5]}"
        )


def _stage_flow(run: Run) -> dict[str, dict[str, int]]:
    rejects = _rejects(run)
    refused = {
        stage: [r["claim_id"] for r in rejects if r["stage"] == stage]
        for stage in STAGES
    }
    claim_ids = _batch_ids(run.batch)
    intake_out = _ids(run.claim)
    coding_out = _ids(run.coded)
    edits_out = _ids(run.edited)
    adjudication_out = _ids(run.adjudicated)
    audit_out = _ids(run.audited)
    _assert_conserved("intake", claim_ids, intake_out, refused["intake"])
    _assert_conserved("coding", intake_out, coding_out, refused["coding"])
    _assert_conserved("edits", coding_out, edits_out, refused["edits"])
    _assert_conserved(
        "adjudication", edits_out, adjudication_out, refused["adjudication"]
    )
    _assert_conserved("audit", adjudication_out, audit_out, refused["audit"])
    return {
        "intake": {
            "in": len(claim_ids),
            "out": len(intake_out),
            "rejected": len(refused["intake"]),
        },
        "coding": {
            "in": len(intake_out),
            "out": len(coding_out),
            "rejected": len(refused["coding"]),
        },
        "edits": {
            "in": len(coding_out),
            "out": len(edits_out),
            "rejected": len(refused["edits"]),
        },
        "adjudication": {
            "in": len(edits_out),
            "out": len(adjudication_out),
            "rejected": len(refused["adjudication"]),
        },
        "audit": {
            "in": len(adjudication_out),
            "out": len(audit_out),
            "rejected": len(refused["audit"]),
        },
    }


def _observed_counts(run: Run) -> dict[str, Any]:
    flow = _stage_flow(run)
    edits = _parse(run.edited, "edits")
    adjudication = _parse(run.adjudicated, "adjudication")
    audit = _parse(run.audited, "audit")
    return {
        "claims_in": flow["intake"]["in"],
        "intake": {k: flow["intake"][k] for k in ("in", "out", "rejected")},
        "coding": {k: flow["coding"][k] for k in ("in", "out", "rejected")},
        "edits": {
            "in": flow["edits"]["in"],
            "out": flow["edits"]["out"],
            "denied_lines": sum(
                1
                for r in edits
                for line in r["edits"]["lines"]
                if line["status"] == "deny"
            ),
        },
        "adjudication": {
            "in": flow["adjudication"]["in"],
            "out": flow["adjudication"]["out"],
            "denied_lines": sum(
                1
                for r in adjudication
                for line in r["adjudication"]["lines"]
                if "denial" in line
            ),
        },
        # AUD-2 (spec/ONTOLOGY.md:398): "A count of findings counts distinct findings." A finding is written, identically,
        # on every claim in its evidence, so one finding sits on several claims. `findings` counts each finding once
        # (the batch has 2); `claims_with_findings` counts the claims that carry one (9 placements). Review W3-F-2.
        "audit": {
            "in": flow["audit"]["in"],
            "out": flow["audit"]["out"],
            "findings": len({json.dumps(f, sort_keys=True) for r in audit for f in r["audit"]["findings"]}),
            "claims_with_findings": sum(1 for r in audit if r["audit"]["findings"]),
        },
    }


def test_p1_conservation(default_run: Run) -> None:
    # P-1 (G-6 over all stages): claims in = claims out + claims refused, at every stage, claim by claim.
    _stage_flow(default_run)
    observed = _observed_counts(default_run)
    assert COUNTS.exists(), (
        f"P-1: {_rel(COUNTS)} does not exist yet; the green cell generates it (cell 3.7)"
    )
    golden = json.loads(COUNTS.read_text(encoding="utf-8"))
    assert observed == golden, (
        f"P-1: stage counts differ from {_rel(COUNTS)}: observed {observed}, golden {golden}"
    )


# ---------------------------------------------------------------------------------------------------------------
# P-2: money (G-2, ADJ-3, S-3)
# ---------------------------------------------------------------------------------------------------------------


def _money(run: Run) -> list[dict[str, Any]]:
    """One row per audited line: member, billed, paid and the adjustments by group (PLAN or MEMB)."""
    rows: list[dict[str, Any]] = []
    for record in _parse(run.audited, "audit"):
        paid_by_line = {line["line"]: line for line in record["adjudication"]["lines"]}
        for line in record["lines"]:
            adjudicated = paid_by_line.get(line["line"])
            if adjudicated is None:
                pytest.fail(
                    f"G-2: claim {record['claim_id']} line {line['line']} has no adjudication entry"
                )
            adjustments = adjudicated["adjustments"]
            rows.append(
                {
                    "claim_id": record["claim_id"],
                    "member_id": record["member"]["member_id"],
                    "billed_cents": line["billed_cents"],
                    "paid_cents": adjudicated["paid_cents"],
                    "PLAN_cents": sum(
                        a["amount_cents"] for a in adjustments if a["group"] == "PLAN"
                    ),
                    "MEMB_cents": sum(
                        a["amount_cents"] for a in adjustments if a["group"] == "MEMB"
                    ),
                }
            )
    return rows


def _totals(rows: Iterable[dict[str, Any]]) -> dict[str, int]:
    keys = ("billed_cents", "paid_cents", "PLAN_cents", "MEMB_cents")
    rows = list(rows)  # a generator would be spent after the first key (test-mechanics fix, wave 3)
    return {key: sum(row[key] for row in rows) for key in keys}


def _control_observed(rows: list[dict[str, Any]]) -> dict[str, Any]:
    members = sorted({row["member_id"] for row in rows})
    return {
        "plan": _totals(rows),
        "members": {
            m: _totals(r for r in rows if r["member_id"] == m) for m in members
        },
    }


def test_p2_control_totals(default_run: Run) -> None:
    # P-2: over the batch, sum billed = sum paid + sum of all adjustments; member and plan totals equal the golden.
    rows = _money(default_run)
    plan = _totals(rows)
    assert (
        plan["billed_cents"]
        == plan["paid_cents"] + plan["PLAN_cents"] + plan["MEMB_cents"]
    ), (
        f"P-2: billed {plan['billed_cents']} != paid {plan['paid_cents']} + PLAN {plan['PLAN_cents']} "
        f"+ MEMB {plan['MEMB_cents']} (cents)"
    )
    observed = _control_observed(rows)
    assert CONTROL.exists(), (
        f"P-2: {_rel(CONTROL)} does not exist yet; the green cell generates it (cell 3.7)"
    )
    golden = json.loads(CONTROL.read_text(encoding="utf-8"))
    assert observed == golden, f"P-2: totals differ from {_rel(CONTROL)}"


# ---------------------------------------------------------------------------------------------------------------
# G-2 (Python half): every line balances, and no amount is a decimal
# ---------------------------------------------------------------------------------------------------------------


def _cents_fields(node: Any, where: str) -> list[str]:
    bad: list[str] = []
    if isinstance(node, dict):
        for key, child in node.items():
            path = f"{where}.{key}"
            if key.endswith("_cents") and (
                not isinstance(child, int) or isinstance(child, bool)
            ):
                bad.append(path)
            bad.extend(_cents_fields(child, path))
    elif isinstance(node, list):
        for index, child in enumerate(node):
            bad.extend(_cents_fields(child, f"{where}[{index}]"))
    return bad


def test_g2_every_line_balances(default_run: Run) -> None:
    # G-2: for every line, billed_cents = paid_cents + sum(adjustments[].amount_cents); every *_cents field is an integer.
    for stage, text in (
        ("intake", default_run.claim),
        ("adjudication", default_run.adjudicated),
        ("audit", default_run.audited),
    ):
        for record in _parse(text, stage):
            bad = _cents_fields(record, record["claim_id"])
            assert not bad, f"G-2: a *_cents field is not an integer: {bad[:3]}"
    unbalanced: list[str] = []
    for row in _money(default_run):
        if (
            row["billed_cents"]
            != row["paid_cents"] + row["PLAN_cents"] + row["MEMB_cents"]
        ):
            unbalanced.append(row["claim_id"])
    assert not unbalanced, (
        f"G-2: {len(unbalanced)} line(s) do not balance to the cent; first claim IDs: {unbalanced[:3]}"
    )


# ---------------------------------------------------------------------------------------------------------------
# G-6: every refusal names its law and one reason code; nothing is dropped
# ---------------------------------------------------------------------------------------------------------------


def test_g6_conservation_and_law_on_every_refusal(default_run: Run) -> None:
    reasons = _reason_codes()
    _stage_flow(default_run)  # nothing dropped or counted twice, stage by stage
    for record in _rejects(default_run):
        assert set(record) == {
            "schema_version",
            "claim_id",
            "stage",
            "law",
            "reason",
        }, (
            f"G-6: reject for {record.get('claim_id')} has unexpected fields {sorted(record)}"
        )
        law = record["law"]
        assert law in LAW_IDS and law.startswith(
            STAGE_LAW_PREFIX.get(record["stage"], "")
        ), (
            f"G-6: reject {record['claim_id']} at stage {record['stage']} names law {law!r}"
        )
        assert record["reason"] in reasons, (
            f"G-6: reject {record['claim_id']} reason {record['reason']!r} is not in reason_codes.csv"
        )
    for record in _parse(default_run.edited, "edits"):
        for line in record["edits"]["lines"]:
            if line["status"] == "deny":
                assert line.get("law") in LAW_IDS and line.get("reason") in reasons, (
                    f"G-6: denied line {line['line']} of {record['claim_id']} lacks a law or a reason code"
                )
    for record in _parse(default_run.adjudicated, "adjudication"):
        for line in record["adjudication"]["lines"]:
            if "denial" in line:
                denial = line["denial"]
                assert denial["law"] in LAW_IDS and denial["reason"] in reasons, (
                    f"G-6: denial on line {line['line']} of {record['claim_id']} lacks a law or a reason code"
                )
            for adjustment in line["adjustments"]:
                assert adjustment["amount_cents"] > 0, (
                    f"G-6: a zero-amount adjustment is written on {record['claim_id']}"
                )
                assert (
                    adjustment["law"] in LAW_IDS and adjustment["reason"] in reasons
                ), (
                    f"G-6: adjustment on {record['claim_id']} lacks a law or a reason code"
                )
    # W3-5 item 4 (ONTOLOGY G-6): an audit finding carries its law and its rule, and no reason code (findings decide
    # no payment). The law is a refusing law; the rule is a lowercase hyphenated name (audited-claim.schema.json).
    for record in _parse(default_run.audited, "audit"):
        for finding in record["audit"]["findings"]:
            law = finding.get("law")
            rule = finding.get("rule")
            assert law in LAW_IDS and isinstance(rule, str) and RULE.fullmatch(rule), (
                f"G-6: finding on {record['claim_id']} lacks a refusing law or a rule name"
            )


# ---------------------------------------------------------------------------------------------------------------
# P-3: replay (G-1, G-5, COD-3)
# ---------------------------------------------------------------------------------------------------------------


def _record_lines(run: Run) -> list[str]:
    """Everything the pipeline writes as records: the audited claims and every refusal, one canonical line each."""
    return _nonblank(run.audited) + _nonblank(run.rejects)


def test_p3_replay_matches_golden(
    tmp_path_factory: pytest.TempPathFactory, java_built: None
) -> None:
    # P-3: sorted by claim ID, in reverse claim-ID order, sorted by (earliest line DOS, claim ID), and with the Python
    # stages on a forced date of 2031-01-01 all give the same set of records; each set equals data/expected/pipeline.jsonl.
    assert PIPELINE.exists(), (
        f"P-3: {_rel(PIPELINE)} does not exist yet; the green cell generates it (cell 3.7)"
    )
    golden = sorted(_nonblank(PIPELINE.read_text(encoding="utf-8")))
    batch_lines = _nonblank(_batch_text())
    by_id = _sorted_lines(batch_lines, key=lambda line: json.loads(line)["id"])
    by_id_reversed = _sorted_lines(
        batch_lines, key=lambda line: json.loads(line)["id"], reverse=True
    )
    by_dos = _sorted_lines(
        batch_lines, key=lambda line: (_batch_dos(line), json.loads(line)["id"])
    )
    replays = {
        "sorted by claim ID": _run(by_id, tmp_path_factory.mktemp("by-id")),
        "reverse claim ID": _run(by_id_reversed, tmp_path_factory.mktemp("reverse")),
        "sorted by DOS, ties by claim ID": _run(
            by_dos, tmp_path_factory.mktemp("by-dos")
        ),
        f"forced clock {FORCED_DATE}": _run(
            _batch_text(), tmp_path_factory.mktemp("forced"), forced=True
        ),
    }
    for name, run in replays.items():
        observed = sorted(_record_lines(run))
        assert observed == golden, (
            f"P-3: replay {name} differs from {_rel(PIPELINE)}: "
            f"{len(observed)} records against {len(golden)} in the golden"
        )
