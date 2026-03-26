"""Integration tests for standalone Topology Gate CLI."""

import json
import subprocess
import sys
from pathlib import Path


def _write_plan(path: Path, with_cycle: bool = False) -> None:
    deps_b = ["A"]
    if with_cycle:
        deps_b = ["A", "ROOT"]
    plan = {
        "meta": {
            "version": "1.0.0",
            "current_iteration": 2,
            "max_iterations": 5,
            "convergence_threshold": 0.9,
            "objective": "Topology integration test",
            "status": "active",
        },
        "structure": [
            {
                "id": "ROOT",
                "name": "root",
                "status": "active",
                "granularity_level": 0,
                "dependencies": [],
                "subtasks": [
                    {
                        "id": "A",
                        "name": "task-a",
                        "status": "pending",
                        "granularity_level": 1,
                        "dependencies": ["ROOT"],
                        "subtasks": [],
                    },
                    {
                        "id": "B",
                        "name": "task-b",
                        "status": "pending",
                        "granularity_level": 1,
                        "dependencies": deps_b,
                        "subtasks": [],
                    },
                ],
            }
        ],
    }
    if with_cycle:
        plan["structure"][0]["dependencies"] = ["B"]
    path.write_text(json.dumps(plan, ensure_ascii=False), encoding="utf-8")


def test_cli_help_runs() -> None:
    result = subprocess.run(
        [sys.executable, "-m", "src.topology_gate", "--help"],
        capture_output=True,
        text=True,
        check=False,
    )
    assert result.returncode == 0
    assert "Usage:" in result.stdout


def test_cli_audit_json_output(tmp_path: Path) -> None:
    plan_path = tmp_path / "plan_tree.json"
    output_path = tmp_path / "report.json"
    sarif_path = tmp_path / "report.sarif"
    _write_plan(plan_path, with_cycle=False)

    result = subprocess.run(
        [
            sys.executable,
            "-m",
            "src.topology_gate",
            str(plan_path),
            "--format",
            "json",
            "--output",
            str(output_path),
            "--sarif-output",
            str(sarif_path),
        ],
        capture_output=True,
        text=True,
        check=False,
    )
    assert result.returncode == 0
    parsed = json.loads(output_path.read_text(encoding="utf-8"))
    assert parsed["stats"]["is_dag"] is True
    assert parsed["gate_decision"] == "pass"
    assert parsed["policy_version"] == "1.1.0"
    assert parsed["decision_reason"]
    assert parsed["severity"] == 0.0
    assert "run_id" in parsed
    assert sarif_path.exists()
    sarif = json.loads(sarif_path.read_text(encoding="utf-8"))
    assert sarif["version"] == "2.1.0"


def test_cli_audit_cycle_returns_nonzero(tmp_path: Path) -> None:
    plan_path = tmp_path / "plan_tree_cycle.json"
    _write_plan(plan_path, with_cycle=True)
    result = subprocess.run(
        [sys.executable, "-m", "src.topology_gate", str(plan_path)],
        capture_output=True,
        text=True,
        check=False,
    )
    assert result.returncode in (1, 2)


def test_cli_baseline_and_suppressions(tmp_path: Path) -> None:
    plan_path = tmp_path / "plan_tree_cycle.json"
    output_path = tmp_path / "report.json"
    baseline_path = tmp_path / "baseline.json"
    suppressions_path = tmp_path / "suppressions.yaml"
    _write_plan(plan_path, with_cycle=True)

    baseline_path.write_text(
        json.dumps({"version": "1.0.0", "generated_at": "", "fingerprints": [], "history": []}),
        encoding="utf-8",
    )
    suppressions_path.write_text("version: '1.0.0'\nsuppressions: []\n", encoding="utf-8")

    subprocess.run(
        [
            sys.executable,
            "-m",
            "src.topology_gate",
            str(plan_path),
            "--output",
            str(output_path),
            "--format",
            "json",
            "--baseline",
            str(baseline_path),
            "--suppressions",
            str(suppressions_path),
            "--update-baseline",
        ],
        capture_output=True,
        text=True,
        check=False,
    )
    baseline = json.loads(baseline_path.read_text(encoding="utf-8"))
    assert len(baseline["fingerprints"]) > 0
    assert len(baseline["history"]) > 0
