"""E2E tests for Topology Gate violation classification."""

import json
from pathlib import Path

from src.topology_gate.engine import classify_violations, validate_result_schema
from src.utils.galois_checker import GaloisChecker


def _write_case(path: Path, case: str) -> None:
    subtasks = [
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
    ]

    if case == "dangling":
        subtasks[1]["dependencies"] = ["NOT_EXISTS"]
    if case == "level_jump":
        subtasks[1]["granularity_level"] = 3

    root = {
        "id": "ROOT",
        "name": "root",
        "status": "active",
        "granularity_level": 0,
        "dependencies": [],
        "subtasks": subtasks,
    }
    if case == "cycle":
        subtasks[0]["dependencies"] = ["ROOT", "B"]
        root["dependencies"] = ["B"]

    plan = {
        "meta": {
            "version": "1.0.0",
            "current_iteration": 3,
            "max_iterations": 5,
            "convergence_threshold": 0.9,
            "objective": "Topology e2e test",
            "status": "active",
        },
        "structure": [root],
    }
    path.write_text(json.dumps(plan, ensure_ascii=False), encoding="utf-8")


def test_cycle_detected_as_high_severity(tmp_path: Path) -> None:
    plan_path = tmp_path / "cycle.json"
    _write_case(plan_path, case="cycle")
    report = GaloisChecker(str(plan_path)).audit()
    violation_types = [v["type"] for v in report["violations"]]
    assert "circular_dependency" in violation_types
    assert report["severity"] >= 0.8


def test_dangling_reference_detected(tmp_path: Path) -> None:
    plan_path = tmp_path / "dangling.json"
    _write_case(plan_path, case="dangling")
    report = GaloisChecker(str(plan_path)).audit()
    violation_types = [v["type"] for v in report["violations"]]
    assert "dangling_reference" in violation_types
    assert report["severity"] >= 0.8


def test_level_jump_detected(tmp_path: Path) -> None:
    plan_path = tmp_path / "level_jump.json"
    _write_case(plan_path, case="level_jump")
    report = GaloisChecker(str(plan_path)).audit()
    violation_types = [v["type"] for v in report["violations"]]
    assert "level_inconsistency" in violation_types


def test_classification_new_known_suppressed() -> None:
    raw = [
        {"type": "orphaned_tasks", "severity": 0.3, "message": "orphan", "nodes": ["A"]},
        {"type": "dangling_reference", "severity": 0.9, "message": "dangling", "nodes": ["B"]},
    ]
    enriched, counts = classify_violations(
        raw_violations=raw,
        baseline={"known_fp_not_matching"},
        suppressions={},
    )
    assert counts["new_count"] == 2
    assert counts["known_count"] == 0
    assert all(item["status"] == "new" for item in enriched)


def test_schema_validation_smoke(tmp_path: Path) -> None:
    schema_path = (
        Path(__file__).parent.parent / "schemas" / "topology-gate-result.schema.json"
    )
    payload = {
        "version": "1.0.0",
        "run_id": "id",
        "timestamp": "2026-01-01T00:00:00+00:00",
        "gate_decision": "pass",
        "policy_version": "1.1.0",
        "decision_reason": "no actionable violations exceed thresholds",
        "severity": 0.0,
        "policy": {"version": "1.0.0", "thresholds": {"pass_lt": 0.3, "warn_lt": 0.8}},
        "stats": {"total_nodes": 1, "total_edges": 0, "max_depth": 0, "is_dag": True},
        "violations": [],
        "governance": {"new_count": 0, "known_count": 0, "suppressed_count": 0, "warnings": []},
        "artifacts": {"json": None, "sarif": None},
    }
    validate_result_schema(payload, schema_path)
