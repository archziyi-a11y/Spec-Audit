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


def test_f_rsn_006_property_without_valid_until_is_allowed() -> None:
    base = _load_fixture("qualification_bundle_mizhi_zuo_pass.json")
    bundle = deepcopy(base)
    ts = datetime(2026, 3, 25, 12, 0, 0, tzinfo=timezone.utc)

    bundle["extractions"] = [
        ex
        for ex in bundle["extractions"]
        if ex.get("document_type") != "lease_contract"
    ]
    bundle["extractions"].append(
        {
            "file_id": "prop_1",
            "document_type": "property_rights",
            "structured": {
                "owner_name": "味之轩贸易有限公司",
            },
        }
    )

    out = audit_from_reasoning_input(
        {
            "qualification_bundle": bundle,
            "optional_context": {"audit_as_of_date": "2026-03-25"},
        },
        checked_at=ts,
    )
    assert out["verdict"] == "pass"
    assert out.get("rule_violations") is None
    AuditResult.model_validate(out)


def test_f_rsn_006_lease_lessee_mismatch_hits_plan_3_2_g3() -> None:
    bundle = _load_fixture("qualification_bundle_mizhi_zuo_pass.json")
    ts = datetime(2026, 3, 25, 12, 0, 0, tzinfo=timezone.utc)

    for ex in bundle["extractions"]:
        if ex.get("document_type") == "lease_contract":
            ex["structured"]["lessee_name"] = "第三方承租主体有限公司"
            break

    out = audit_from_reasoning_input(
        {
            "qualification_bundle": bundle,
            "optional_context": {"audit_as_of_date": "2026-03-25"},
        },
        checked_at=ts,
    )
    assert out["verdict"] == "fail"
    rules = out.get("rule_violations") or []
    assert any(v.get("rule_id") == "PLAN-3.2-G3" for v in rules)
    AuditResult.model_validate(out)


def test_f_rsn_006_property_unparsed_valid_until_warns_only() -> None:
    base = _load_fixture("qualification_bundle_mizhi_zuo_pass.json")
    bundle = deepcopy(base)
    ts = datetime(2026, 3, 25, 12, 0, 0, tzinfo=timezone.utc)

    bundle["extractions"] = [
        ex
        for ex in bundle["extractions"]
        if ex.get("document_type") != "lease_contract"
    ]
    bundle["extractions"].append(
        {
            "file_id": "prop_2",
            "document_type": "property_rights",
            "structured": {
                "owner_name": "味之轩贸易有限公司",
                "valid_until": "见附件",
            },
        }
    )

    out = audit_from_reasoning_input(
        {
            "qualification_bundle": bundle,
            "optional_context": {"audit_as_of_date": "2026-03-25"},
        },
        checked_at=ts,
    )
    assert out["verdict"] == "needs_manual_review"
    rules = out.get("rule_violations") or []
    g4_warnings = [v for v in rules if v.get("rule_id") == "PLAN-3.2-G4"]
    assert g4_warnings
    assert any(v.get("severity") == "warning" for v in g4_warnings)
    AuditResult.model_validate(out)
