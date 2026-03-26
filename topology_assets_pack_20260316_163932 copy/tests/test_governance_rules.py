"""Governance guardrail tests for suppressions and baseline updates."""

from __future__ import annotations

import json
from pathlib import Path

from src.topology_gate.engine import load_suppressions, save_baseline


def test_invalid_suppressions_are_ignored_with_warnings(tmp_path: Path) -> None:
    suppressions_path = tmp_path / "suppressions.yaml"
    suppressions_path.write_text(
        "\n".join(
            [
                "version: '1.0.0'",
                "suppressions:",
                "  - fingerprint: fp_missing_owner",
                "    reason: test",
                "    ticket: ARCH-1",
                "    expires_at: '2099-01-01T00:00:00Z'",
                "  - fingerprint: fp_expired",
                "    owner: team-x",
                "    reason: test",
                "    ticket: ARCH-2",
                "    expires_at: '2000-01-01T00:00:00Z'",
            ]
        ),
        encoding="utf-8",
    )
    loaded, warnings = load_suppressions(
        suppressions_path,
        {
            "suppression_requires_owner": True,
            "suppression_requires_reason": True,
            "suppression_requires_expiry": True,
            "suppression_requires_ticket": True,
        },
    )
    assert loaded == {}
    assert len(warnings) >= 2


def test_baseline_update_writes_history(tmp_path: Path) -> None:
    baseline_path = tmp_path / "baseline.json"
    save_baseline(
        baseline_path,
        fingerprints=["a", "b", "a"],
        updated_by="ci-test",
        reason="explicit-update",
    )
    payload = json.loads(baseline_path.read_text(encoding="utf-8"))
    assert payload["fingerprints"] == ["a", "b"]
    assert len(payload["history"]) == 1
    assert payload["history"][0]["updated_by"] == "ci-test"
