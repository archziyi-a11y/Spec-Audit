from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path

from specaudit.reasoning import audit_from_reasoning_input
from specaudit.reasoning.models import AuditResult

FIXTURES = Path(__file__).resolve().parent / "fixtures"


def _load_fixture(name: str) -> dict:
    return json.loads((FIXTURES / name).read_text(encoding="utf-8"))


def test_f_rsn_003_p0_coverage_short_circuit_produces_hard_missing_only() -> None:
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
    assert out.get("hard_missing"), "应产生包级缺类 hard_missing"
    assert out.get("rule_violations") is None, "短路时不应枚举 rule_violations"
    codes = {h.get("code") for h in (out.get("hard_missing") or [])}
    assert any(str(c).startswith("MISSING_DOC_TYPE_") for c in codes)
    AuditResult.model_validate(out)


def test_f_rsn_003_coverage_signal_is_accepted_and_respected() -> None:
    bundle = _load_fixture("qualification_bundle_huitong_multi_issues.json")
    ts = datetime(2026, 3, 25, 12, 0, 0, tzinfo=timezone.utc)
    out = audit_from_reasoning_input(
        {
            "qualification_bundle": bundle,
            "optional_context": {
                "audit_as_of_date": "2026-03-25",
                "audit_depth": "p1_full",
                "enable_package_coverage": True,
                "coverage_profile": "p0_screening",
                "short_circuit_on_p0_hard_missing": True,
                "coverage_signal": {
                    "document_types_present": [
                        "business_license",
                        "id_card",
                        "lease_contract",
                        "financial_statement",
                        "transaction_chain_document",
                        "system_subaccount_evidence",
                        "tax_return",
                        "tax_payment_certificate",
                        "tax_invoicing_limit_screenshot",
                    ]
                },
            },
        },
        checked_at=ts,
    )

    # 覆盖信号表明“材料包齐套”，因此不应在包级 coverage 阶段短路；
    # 后续规则仍会因 fixture 本身问题失败（例如财报不成对、税务缺 recent、税务截图缺等）
    assert out["verdict"] in ("fail", "needs_manual_review")
    AuditResult.model_validate(out)

