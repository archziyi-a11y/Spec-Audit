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


def _audit(bundle: dict, optional_context: dict | None = None) -> dict:
    ts = datetime(2026, 3, 25, 12, 0, 0, tzinfo=timezone.utc)
    ctx = {"audit_as_of_date": "2026-03-25"}
    if optional_context:
        ctx.update(optional_context)
    return audit_from_reasoning_input(
        {
            "qualification_bundle": bundle,
            "optional_context": ctx,
        },
        checked_at=ts,
    )


def test_f_rsn_008_four_flows_strict_incomplete_is_fail() -> None:
    bundle = _load_fixture("qualification_bundle_mizhi_chain1_missing.json")
    out = _audit(bundle, {"four_flows_strictness": "strict"})
    assert out["verdict"] == "fail"
    rules = out.get("rule_violations") or []
    flow_rules = [v for v in rules if v.get("rule_id") == "PLAN-3.2.1-3.1"]
    assert flow_rules
    assert any(v.get("severity") == "error" for v in flow_rules)
    AuditResult.model_validate(out)


def test_f_rsn_008_four_flows_observe_incomplete_is_manual_review() -> None:
    bundle = _load_fixture("qualification_bundle_mizhi_chain1_missing.json")
    out = _audit(bundle, {"four_flows_strictness": "observe"})
    assert out["verdict"] == "needs_manual_review"
    rules = out.get("rule_violations") or []
    flow_rules = [v for v in rules if v.get("rule_id") == "PLAN-3.2.1-3.1"]
    assert flow_rules
    assert any(v.get("severity") == "info" for v in flow_rules)
    AuditResult.model_validate(out)


def test_f_rsn_008_missing_second_chain_is_fail() -> None:
    bundle = deepcopy(_load_fixture("qualification_bundle_mizhi_zuo_pass.json"))
    bundle["extractions"] = [
        ex
        for ex in bundle["extractions"]
        if not (
            ex.get("document_type") == "transaction_chain_document"
            and str((ex.get("structured") or {}).get("chain_index")) == "2"
        )
    ]
    out = _audit(bundle, {"four_flows_strictness": "strict"})
    assert out["verdict"] == "fail"
    messages = [str(v.get("message", "")) for v in (out.get("rule_violations") or [])]
    assert any("业务链 2" in msg for msg in messages)
    AuditResult.model_validate(out)


def test_f_rsn_008_p0_hard_missing_maps_to_bundle_document_type_field() -> None:
    bundle = _load_fixture("qualification_bundle_huitong_multi_issues.json")
    out = _audit(
        bundle,
        {
            "enable_package_coverage": True,
            "coverage_profile": "p0_screening",
            "short_circuit_on_p0_hard_missing": True,
        },
    )
    assert out["verdict"] == "fail"
    hard_missing = out.get("hard_missing") or []
    assert hard_missing
    assert all(
        item.get("field") == "qualification_bundle.extractions[].document_type"
        for item in hard_missing
    )
    assert out.get("rule_violations") is None
    AuditResult.model_validate(out)
