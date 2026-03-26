"""F-RSN-001：audit_from_reasoning_input 与契约对齐测试。"""

from __future__ import annotations

import json
from datetime import date, datetime, timezone
from pathlib import Path
from uuid import UUID

from specaudit.reasoning import audit_from_reasoning_input
from specaudit.reasoning.models import AuditResult

FIXTURES = Path(__file__).resolve().parent / "fixtures"


def _assert_audit_result_shape(d: dict) -> None:
    assert "audit_id" in d and "verdict" in d and "checked_at" in d
    assert d["verdict"] in ("pass", "fail", "needs_manual_review")
    UUID(str(d["audit_id"]))


def test_structured_license_pass_fixture_matches_etl_contract() -> None:
    """与 business_license_schema 对齐的快照样例 → pass。"""
    path = FIXTURES / "structured_license_pass.json"
    raw = json.loads(path.read_text(encoding="utf-8"))
    fixed = UUID("00000000-0000-4000-8000-0000000000a1")
    ts = datetime(2026, 3, 25, 12, 0, 0, tzinfo=timezone.utc)
    out = audit_from_reasoning_input(
        {"structured_license": raw},
        audit_id=fixed,
        checked_at=ts,
    )
    _assert_audit_result_shape(out)
    assert out["verdict"] == "pass"
    AuditResult.model_validate(out)


def test_structured_license_fail_missing_uscc() -> None:
    out = audit_from_reasoning_input(
        {
            "structured_license": {
                "document_type": "business_license",
                "extraction_confidence": 0.9,
                "valid_until": "2099-12-31",
            }
        },
        audit_id=UUID("00000000-0000-4000-8000-0000000000b1"),
        checked_at=datetime(2026, 3, 25, tzinfo=timezone.utc),
    )
    assert out["verdict"] == "fail"
    assert out.get("hard_missing")
    assert any(h["code"] == "MISSING_USCC" for h in out["hard_missing"])


def test_structured_license_fail_expired() -> None:
    out = audit_from_reasoning_input(
        {
            "structured_license": {
                "document_type": "business_license",
                "unified_social_credit_code": "91110000MA01234567",
                "extraction_confidence": 0.9,
                "valid_until": "2020-01-01",
            },
            "optional_context": {"audit_as_of_date": "2026-03-25"},
        },
        audit_id=UUID("00000000-0000-4000-8000-0000000000c1"),
        checked_at=datetime(2026, 3, 25, tzinfo=timezone.utc),
    )
    assert out["verdict"] == "fail"
    assert out.get("rule_violations")
    assert any(v["rule_id"] == "PLAN-3.2-G2" for v in out["rule_violations"])


def test_structured_license_needs_manual_review_unknown_doc_type() -> None:
    out = audit_from_reasoning_input(
        {
            "structured_license": {
                "document_type": "unknown",
                "extraction_confidence": 1.0,
            }
        },
    )
    assert out["verdict"] == "needs_manual_review"


def test_structured_license_needs_manual_review_low_confidence() -> None:
    out = audit_from_reasoning_input(
        {
            "structured_license": {
                "document_type": "business_license",
                "unified_social_credit_code": "91110000MA01234567",
                "valid_until": "2099-12-31",
                "extraction_confidence": 0.3,
            }
        },
    )
    assert out["verdict"] == "needs_manual_review"


def test_etl_error_extract_failed() -> None:
    out = audit_from_reasoning_input(
        {
            "etl_error": {
                "code": "ETL_EXTRACT_FAILED",
                "message": "VLM 无法解析版式",
                "details": {"file_id": "f1"},
            }
        },
    )
    assert out["verdict"] == "needs_manual_review"
    hm = out.get("hard_missing") or []
    hit = next(h for h in hm if h["code"] == "ILLEGIBLE_SCAN")
    assert hit.get("details", {}).get("etl_code") == "ETL_EXTRACT_FAILED"


def test_etl_error_unsupported_media_fail() -> None:
    out = audit_from_reasoning_input(
        {"etl_error": {"code": "ETL_UNSUPPORTED_MEDIA", "message": "bad kind"}},
    )
    assert out["verdict"] == "fail"


def test_etl_error_payload_unreadable_fail() -> None:
    out = audit_from_reasoning_input(
        {"etl_error": {"code": "ETL_PAYLOAD_UNREADABLE", "message": "cannot read"}},
    )
    assert out["verdict"] == "fail"
    assert any(h["code"] == "DOC_TYPE_UNKNOWN" for h in (out.get("hard_missing") or []))


def test_etl_error_vlm_timeout() -> None:
    out = audit_from_reasoning_input(
        {"etl_error": {"code": "ETL_VLM_TIMEOUT", "message": "timeout"}},
    )
    assert out["verdict"] == "needs_manual_review"


def test_qualification_bundle_empty_fail_missing_license() -> None:
    out = audit_from_reasoning_input(
        {
            "qualification_bundle": {
                "submission_id": "00000000-0000-4000-8000-000000000099",
                "extractions": [],
            }
        },
    )
    assert out["verdict"] == "fail"
    hard_missing = out.get("hard_missing") or []
    assert any(h.get("code") == "MISSING_BUSINESS_LICENSE" for h in hard_missing)
    rule_violations = out.get("rule_violations") or []
    assert any(v.get("rule_id") == "PLAN-3.2.1-1.1" for v in rule_violations)


def test_invalid_input_extra_top_level_key() -> None:
    out = audit_from_reasoning_input(
        {
            "structured_license": {
                "document_type": "business_license",
                "unified_social_credit_code": "91110000MA01234567",
                "extraction_confidence": 0.9,
                "valid_until": "2099-12-31",
            },
            "extra": 1,
        },
    )
    assert out["verdict"] == "needs_manual_review"
    violations = out.get("rule_violations") or []
    assert any(v.get("rule_id") == "RSN-INVALID-INPUT" for v in violations)


def test_invalid_input_ambiguous_branches() -> None:
    out = audit_from_reasoning_input(
        {
            "structured_license": {
                "document_type": "business_license",
                "unified_social_credit_code": "91110000MA01234567",
                "extraction_confidence": 0.9,
                "valid_until": "2099-12-31",
            },
            "etl_error": {"code": "ETL_EXTRACT_FAILED", "message": "x"},
        },
    )
    assert out["verdict"] == "needs_manual_review"
    violations = out.get("rule_violations") or []
    assert any(v.get("rule_id") == "RSN-INVALID-INPUT" for v in violations)


def test_valid_until_long_term_pass() -> None:
    out = audit_from_reasoning_input(
        {
            "structured_license": {
                "document_type": "business_license",
                "unified_social_credit_code": "91110000MA01234567",
                "extraction_confidence": 0.9,
                "valid_until": "长期",
            }
        },
        checked_at=datetime(2026, 3, 25, tzinfo=timezone.utc),
    )
    assert out["verdict"] == "pass"


def test_license_rules_validity_status_direct() -> None:
    from specaudit.reasoning.license_rules import validity_status

    as_of = date(2026, 3, 25)
    assert validity_status("2099-12-31", as_of=as_of)[0] == "ok"
    assert validity_status("长期", as_of=as_of)[0] == "ok"
    assert validity_status("2020-01-01", as_of=as_of)[0] == "expired"


def test_package_docstring() -> None:
    import specaudit.reasoning as r

    assert "audit_from_reasoning_input" in r.__doc__ or r.__doc__
