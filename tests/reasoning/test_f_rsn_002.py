from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path

from specaudit.reasoning import audit_from_reasoning_input
from specaudit.reasoning.models import AuditResult

FIXTURES = Path(__file__).resolve().parent / "fixtures"


def _load_fixture(name: str) -> dict:
    return json.loads((FIXTURES / name).read_text(encoding="utf-8"))


def test_f_rsn_002_mizhi_zuo_all_pass() -> None:
    bundle = _load_fixture("qualification_bundle_mizhi_zuo_pass.json")
    ts = datetime(2026, 3, 25, 12, 0, 0, tzinfo=timezone.utc)
    out = audit_from_reasoning_input(
        {
            "qualification_bundle": bundle,
            "optional_context": {
                "audit_as_of_date": "2026-03-25",
                "four_flows_strictness": "strict",
            },
        },
        checked_at=ts,
    )
    assert out["verdict"] == "pass"
    assert out.get("hard_missing") is None
    assert out.get("rule_violations") is None
    AuditResult.model_validate(out)


def test_f_rsn_002_shidatui_two_violations() -> None:
    bundle = _load_fixture("qualification_bundle_shidatui_two_violations.json")
    ts = datetime(2026, 3, 25, 12, 0, 0, tzinfo=timezone.utc)
    out = audit_from_reasoning_input(
        {
            "qualification_bundle": bundle,
            "optional_context": {
                "audit_as_of_date": "2026-03-25",
                "four_flows_strictness": "strict",
            },
        },
        checked_at=ts,
    )
    assert out["verdict"] == "fail"
    rule_ids = {v.get("rule_id") for v in (out.get("rule_violations") or [])}
    assert "PLAN-3.2.1-3.1" in rule_ids  # 四流合一
    assert "PLAN-3.2.1-2.2" in rule_ids  # 实经营场所租赁/产权材料
    assert "PLAN-3.2-G3" in rule_ids  # 租赁合同承租人/有效期
    AuditResult.model_validate(out)


def test_f_rsn_002_huitong_multi_issues() -> None:
    bundle = _load_fixture("qualification_bundle_huitong_multi_issues.json")
    ts = datetime(2026, 3, 25, 12, 0, 0, tzinfo=timezone.utc)
    out = audit_from_reasoning_input(
        {
            "qualification_bundle": bundle,
            "optional_context": {
                "audit_as_of_date": "2026-03-25",
                "four_flows_strictness": "strict",
            },
        },
        checked_at=ts,
    )
    assert out["verdict"] == "fail"
    rule_ids = {v.get("rule_id") for v in (out.get("rule_violations") or [])}
    # 至少覆盖平台审核表中的关键维度
    assert "PLAN-3.2.1-1.1" in rule_ids  # 身份证
    assert "PLAN-3.2.1-2.2" in rule_ids  # 实经营场所租赁/产权材料
    assert "PLAN-3.2.1-3.2" in rule_ids  # 财务报表
    assert "PLAN-3.2.1-3.3" in rule_ids  # 系统历史交易数据
    assert "PLAN-3.2.1-4.1" in rule_ids  # 税务材料组合
    AuditResult.model_validate(out)


def test_f_rsn_002_four_flows_lenient_changes_verdict() -> None:
    bundle = _load_fixture("qualification_bundle_mizhi_chain1_missing.json")
    ts = datetime(2026, 3, 25, 12, 0, 0, tzinfo=timezone.utc)
    out = audit_from_reasoning_input(
        {
            "qualification_bundle": bundle,
            "optional_context": {
                "audit_as_of_date": "2026-03-25",
                "four_flows_strictness": "lenient",
            },
        },
        checked_at=ts,
    )
    assert out["verdict"] == "needs_manual_review"
    rv = out.get("rule_violations") or []
    chain = [v for v in rv if v.get("rule_id") == "PLAN-3.2.1-3.1"]
    assert chain, "应存在四流合一校验"
    assert any(v.get("severity") == "warning" for v in chain)
    AuditResult.model_validate(out)

