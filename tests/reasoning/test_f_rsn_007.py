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


def _audit(bundle: dict) -> dict:
    ts = datetime(2026, 3, 25, 12, 0, 0, tzinfo=timezone.utc)
    return audit_from_reasoning_input(
        {
            "qualification_bundle": bundle,
            "optional_context": {"audit_as_of_date": "2026-03-25"},
        },
        checked_at=ts,
    )


def test_f_rsn_007_financial_windows_align_with_etl_004_fields() -> None:
    bundle = deepcopy(_load_fixture("qualification_bundle_mizhi_zuo_pass.json"))
    # F-ETL-004：financial_statement 含 entity_name、statement_kind、period_bucket；
    # extraction_confidence 不影响判定。
    for ex in bundle["extractions"]:
        if ex.get("document_type") == "financial_statement":
            ex["structured"]["extraction_confidence"] = 0.91

    out = _audit(bundle)
    assert out["verdict"] == "pass"
    assert out.get("rule_violations") is None
    AuditResult.model_validate(out)


def test_f_rsn_007_missing_recent_income_statement_hits_plan_3_2_1_3_2() -> None:
    bundle = deepcopy(_load_fixture("qualification_bundle_mizhi_zuo_pass.json"))
    bundle["extractions"] = [
        ex
        for ex in bundle["extractions"]
        if not (
            ex.get("document_type") == "financial_statement"
            and (ex.get("structured") or {}).get("statement_kind") == "income_statement"
            and (ex.get("structured") or {}).get("period_bucket") == "recent"
        )
    ]

    out = _audit(bundle)
    assert out["verdict"] == "fail"
    rules = out.get("rule_violations") or []
    assert any(v.get("rule_id") == "PLAN-3.2.1-3.2" for v in rules)
    AuditResult.model_validate(out)


def test_f_rsn_007_tax_window_supports_equivalent_period_bucket_alias() -> None:
    bundle = deepcopy(_load_fixture("qualification_bundle_mizhi_zuo_pass.json"))
    for ex in bundle["extractions"]:
        if ex.get("document_type") in {"tax_return", "tax_payment_certificate"}:
            structured = ex.get("structured") or {}
            bucket = structured.pop("period_bucket", None)
            structured["tax_period_bucket"] = bucket
            ex["structured"] = structured

    out = _audit(bundle)
    assert out["verdict"] == "pass"
    assert out.get("rule_violations") is None
    AuditResult.model_validate(out)

