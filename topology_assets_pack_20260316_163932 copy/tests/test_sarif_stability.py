"""SARIF stability tests for ruleId/level/fingerprint mappings."""

from __future__ import annotations

from pathlib import Path

from src.topology_gate.engine import result_to_sarif


def test_sarif_rule_and_fingerprint_stability() -> None:
    plan = Path("fixtures/plan_trees/cycle_basic.json")
    result = {
        "version": "1.0.0",
        "violations": [
            {
                "fingerprint": "abc123def4567890",
                "type": "circular_dependency",
                "severity": 1.0,
                "message": "Cycle detected",
                "nodes": ["A", "B"],
                "status": "new",
                "suppression_reason": None,
            }
        ],
    }
    sarif_1 = result_to_sarif(result, plan)
    sarif_2 = result_to_sarif(result, plan)

    r1 = sarif_1["runs"][0]["results"][0]
    r2 = sarif_2["runs"][0]["results"][0]
    assert r1["ruleId"] == "topology/circular_dependency"
    assert r1["level"] == "error"
    assert r1["fingerprints"]["primaryLocationLineHash"] == "abc123def4567890"
    assert r1["ruleId"] == r2["ruleId"]
    assert r1["level"] == r2["level"]
    assert r1["fingerprints"] == r2["fingerprints"]


def test_sarif_level_mapping_warning() -> None:
    plan = Path("fixtures/plan_trees/level_jump_basic.json")
    result = {
        "version": "1.0.0",
        "violations": [
            {
                "fingerprint": "warn123456789000",
                "type": "level_inconsistency",
                "severity": 0.4,
                "message": "Level mismatch",
                "nodes": ["B"],
                "status": "new",
                "suppression_reason": None,
            }
        ],
    }
    sarif = result_to_sarif(result, plan)
    assert sarif["runs"][0]["results"][0]["level"] == "warning"
