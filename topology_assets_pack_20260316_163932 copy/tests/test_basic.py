"""Basic tests for standalone Topology Gate."""

import json
from pathlib import Path

from src.topology_gate.engine import derive_decision, violation_fingerprint
from src.utils.galois_checker import GaloisChecker


def _write_plan(path: Path) -> None:
    plan = {
        "meta": {
            "version": "1.0.0",
            "current_iteration": 1,
            "max_iterations": 5,
            "convergence_threshold": 0.9,
            "objective": "Topology test",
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
                        "dependencies": ["A"],
                        "subtasks": [],
                    },
                ],
            }
        ],
    }
    path.write_text(json.dumps(plan, ensure_ascii=False), encoding="utf-8")


def test_galois_checker_clean_graph(tmp_path: Path) -> None:
    plan_path = tmp_path / "plan_tree.json"
    _write_plan(plan_path)

    result = GaloisChecker(str(plan_path)).audit()

    assert result["is_valid_dag"] is True
    assert result["severity"] == 0.0
    assert result["graph_stats"]["is_dag"] is True
    assert result["graph_stats"]["total_nodes"] == 3


def test_topology_gate_module_import() -> None:
    from src.topology_gate import GaloisChecker as ExportedChecker

    assert ExportedChecker is GaloisChecker


def test_topology_gate_cli_module_import() -> None:
    from src.topology_gate.cli import app

    assert app is not None


def test_no_legacy_imports_in_topology_gate_surface() -> None:
    root = Path(__file__).parent.parent / "src" / "topology_gate"
    forbidden = ("src.cli", "src.core", "src.agents")
    for py_file in root.glob("*.py"):
        content = py_file.read_text(encoding="utf-8")
        assert not any(token in content for token in forbidden)


def test_violation_fingerprint_stable() -> None:
    violation = {
        "type": "dangling_reference",
        "nodes": ["A", "B"],
        "message": "A depends on missing X",
    }
    fp1 = violation_fingerprint(violation)
    fp2 = violation_fingerprint(
        {"type": "dangling_reference", "nodes": ["B", "A"], "message": "A depends on missing X"}
    )
    assert fp1 == fp2


def test_decision_blocks_new_high_severity() -> None:
    decision, severity, reason = derive_decision(
        [
            {
                "fingerprint": "f1",
                "type": "circular_dependency",
                "severity": 1.0,
                "message": "cycle",
                "nodes": ["A", "B"],
                "status": "new",
                "suppression_reason": None,
            }
        ],
        {"pass_lt": 0.3, "warn_lt": 0.8},
    )
    assert decision == "block"
    assert severity == 1.0
    assert "warn_lt" in reason
