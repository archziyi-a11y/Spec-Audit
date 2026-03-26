"""Run fixture matrix and emit a machine-readable summary."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from src.topology_gate.engine import DEFAULT_POLICY, classify_violations, derive_decision
from src.utils.galois_checker import GaloisChecker


def evaluate_fixture(path: Path) -> dict:
    raw = GaloisChecker(str(path)).audit()
    classified, governance = classify_violations(raw.get("violations", []), baseline=set(), suppressions={})
    decision, severity, _reason = derive_decision(
        classified, DEFAULT_POLICY.get("decision_thresholds", {})
    )
    return {
        "fixture": path.name,
        "decision": decision,
        "severity": round(float(severity), 6),
        "violation_count": len(classified),
        "governance": governance,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="Run Topology Gate fixture matrix")
    parser.add_argument(
        "--fixtures-dir",
        default="fixtures/plan_trees",
        help="Directory containing fixture plan trees",
    )
    parser.add_argument(
        "--output",
        default="reports/fixture-matrix-summary.json",
        help="Output summary path",
    )
    args = parser.parse_args()

    fixtures_dir = Path(args.fixtures_dir)
    output_path = Path(args.output)
    output_path.parent.mkdir(parents=True, exist_ok=True)

    rows = []
    for fixture in sorted(fixtures_dir.glob("*.json")):
        rows.append(evaluate_fixture(fixture))

    payload = {
        "version": "1.0.0",
        "fixtures_dir": str(fixtures_dir),
        "total": len(rows),
        "results": rows,
    }
    output_path.write_text(json.dumps(payload, indent=2), encoding="utf-8")
    print(f"fixture_matrix_total={len(rows)} output={output_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
