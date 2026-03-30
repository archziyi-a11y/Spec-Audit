from __future__ import annotations

import json
from copy import deepcopy
from datetime import datetime, timezone
from pathlib import Path

from specaudit.reasoning import audit_from_reasoning_input
from specaudit.reasoning.models import AuditResult

FIXTURES = Path(__file__).resolve().parent / "fixtures"


def _load_fixture(name: str) -> dict:
    return json.loads((FIXTURES / name).read_text(encoding="utf-8"))


def test_f_rsn_010_p0_gate_runs_stage1_before_short_circuit() -> None:
    bundle = deepcopy(_load_fixture("qualification_bundle_mizhi_zuo_pass.json"))
    ts = datetime(2026, 3, 25, 12, 0, 0, tzinfo=timezone.utc)

    for ex in bundle["extractions"]:
        if ex.get("document_type") == "business_license":
            ex["structured"]["valid_until"] = None
            break

    out = audit_from_reasoning_input(
        {
            "qualification_bundle": bundle,
            "optional_context": {
                "audit_as_of_date": "2026-03-25",
                "audit_depth": "p0_gate",
            },
        },
        checked_at=ts,
    )

    assert out["verdict"] == "fail"
    codes = {h.get("code") for h in (out.get("hard_missing") or [])}
    assert "MISSING_VALID_UNTIL" in codes
    assert out.get("rule_violations") is None
    AuditResult.model_validate(out)


def test_f_rsn_010_p0_gate_skips_stage2_rule_checks() -> None:
    bundle = _load_fixture("qualification_bundle_mizhi_chain1_missing.json")
    ts = datetime(2026, 3, 25, 12, 0, 0, tzinfo=timezone.utc)

    out = audit_from_reasoning_input(
        {
            "qualification_bundle": bundle,
            "optional_context": {
                "audit_as_of_date": "2026-03-25",
                "audit_depth": "p0_gate",
                "four_flows_strictness": "strict",
            },
        },
        checked_at=ts,
    )

    assert out["verdict"] == "pass"
    assert out.get("hard_missing") is None
    assert out.get("rule_violations") is None
    AuditResult.model_validate(out)


def test_f_rsn_010_p0_gate_expired_license_is_warning_not_fail() -> None:
    """门禁语义：执照过期不记 error，整体不因 G2 单独 fail（待人工复核）。"""
    bundle = deepcopy(_load_fixture("qualification_bundle_mizhi_zuo_pass.json"))
    ts = datetime(2026, 3, 27, 12, 0, 0, tzinfo=timezone.utc)

    for ex in bundle["extractions"]:
        if ex.get("document_type") == "business_license":
            ex["structured"]["valid_until"] = "2026-01-01"
            break

    out = audit_from_reasoning_input(
        {
            "qualification_bundle": bundle,
            "optional_context": {
                "audit_as_of_date": "2026-03-27",
                "audit_depth": "p0_gate",
            },
        },
        checked_at=ts,
    )

    assert out["verdict"] == "needs_manual_review"
    rvs = out.get("rule_violations") or []
    g2 = [v for v in rvs if v.get("rule_id") == "PLAN-3.2-G2"]
    assert len(g2) == 1
    assert g2[0].get("severity") == "warning"
    assert out.get("hard_missing") is None
    AuditResult.model_validate(out)


def test_f_rsn_010_legacy_flags_map_to_p0_gate() -> None:
    bundle = _load_fixture("qualification_bundle_huitong_multi_issues.json")
    ts = datetime(2026, 3, 25, 12, 0, 0, tzinfo=timezone.utc)

    out = audit_from_reasoning_input(
        {
            "qualification_bundle": bundle,
            "optional_context": {
                "audit_as_of_date": "2026-03-25",
                "enable_package_coverage": True,
                "coverage_profile": "p0_screening",
                "short_circuit_on_p0_hard_missing": True,
            },
        },
        checked_at=ts,
    )

    assert out["verdict"] == "fail"
    assert out.get("hard_missing")
    # 旧字段组合应映射为 p0_gate：不跑阶段2规则枚举
    assert out.get("rule_violations") is None
    AuditResult.model_validate(out)
