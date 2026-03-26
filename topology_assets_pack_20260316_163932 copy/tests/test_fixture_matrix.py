"""Fixture matrix tests for topology behavior regressions."""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

import pytest

from src.topology_gate.engine import DEFAULT_POLICY, classify_violations, derive_decision
from src.utils.galois_checker import GaloisChecker


FIXTURES_DIR = Path(__file__).parent.parent / "fixtures" / "plan_trees"


def _evaluate(path: Path) -> tuple[str, float, int]:
    raw = GaloisChecker(str(path)).audit()
    classified, _counts = classify_violations(raw.get("violations", []), baseline=set(), suppressions={})
    decision, severity, _ = derive_decision(classified, DEFAULT_POLICY.get("decision_thresholds", {}))
    return decision, float(severity), len(classified)


@pytest.mark.parametrize(
    "fixture_name,expected_decision",
    [
        ("clean_simple.json", "pass"),
        ("clean_branch.json", "pass"),
        ("cycle_basic.json", "block"),
        ("dangling_basic.json", "block"),
        ("level_jump_basic.json", "warn"),
        ("mixed_structural.json", "block"),
        ("legacy_debt_known.json", "block"),
        ("legacy_debt_multi.json", "block"),
    ],
)
def test_fixture_expected_decision(fixture_name: str, expected_decision: str) -> None:
    decision, _severity, _count = _evaluate(FIXTURES_DIR / fixture_name)
    assert decision == expected_decision


def test_fixture_matrix_summary_script(tmp_path: Path) -> None:
    output_path = tmp_path / "fixture-matrix-summary.json"
    result = subprocess.run(
        [
            sys.executable,
            "-m",
            "scripts.run_fixture_matrix",
            "--fixtures-dir",
            str(FIXTURES_DIR),
            "--output",
            str(output_path),
        ],
        check=False,
        capture_output=True,
        text=True,
    )
    assert result.returncode == 0
    payload = json.loads(output_path.read_text(encoding="utf-8"))
    assert payload["total"] >= 8
    assert all({"fixture", "decision", "severity", "violation_count"} <= set(item) for item in payload["results"])
