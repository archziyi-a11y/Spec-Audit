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


def test_f_rsn_005_id_card_expired_hits_plan_3_2_g1() -> None:
    bundle = _load_fixture("qualification_bundle_mizhi_zuo_pass.json")
    ts = datetime(2026, 3, 25, 12, 0, 0, tzinfo=timezone.utc)

    for ex in bundle["extractions"]:
        if ex.get("document_type") == "id_card":
            ex["structured"]["id_valid_until"] = "2020-01-01"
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
    assert any(v.get("rule_id") == "PLAN-3.2-G1" for v in rules)
    AuditResult.model_validate(out)


def test_f_rsn_005_subject_normalization_keeps_lease_valid() -> None:
    bundle = _load_fixture("qualification_bundle_mizhi_zuo_pass.json")
    ts = datetime(2026, 3, 25, 12, 0, 0, tzinfo=timezone.utc)
    legal_name = ""

    for ex in bundle["extractions"]:
        if ex.get("document_type") == "business_license":
            legal_name = str((ex.get("structured") or {}).get("legal_name") or "")
            break

    for ex in bundle["extractions"]:
        if ex.get("document_type") == "lease_contract":
            ex["structured"]["lessee_name"] = f"  {legal_name}  "
            break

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


def test_f_rsn_005_principal_id_required_by_channel() -> None:
    base = _load_fixture("qualification_bundle_mizhi_zuo_pass.json")
    bundle = deepcopy(base)
    ts = datetime(2026, 3, 25, 12, 0, 0, tzinfo=timezone.utc)

    for ex in bundle["extractions"]:
        if ex.get("document_type") == "id_card":
            ex["structured"]["holder_role"] = "legal_representative"
            break

    out = audit_from_reasoning_input(
        {
            "qualification_bundle": bundle,
            "optional_context": {
                "audit_as_of_date": "2026-03-25",
                "channel": "principal_required",
            },
        },
        checked_at=ts,
    )
    assert out["verdict"] == "fail"
    rules = out.get("rule_violations") or []
    msgs = [str(v.get("message", "")) for v in rules]
    assert any(v.get("rule_id") == "PLAN-3.2-G1" for v in rules)
    assert any("负责人" in m for m in msgs)
    AuditResult.model_validate(out)
