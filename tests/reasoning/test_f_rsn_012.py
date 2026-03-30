"""F-RSN-012：无执照时包级缺类与 MISSING_BUSINESS_LICENSE 并列。"""

from __future__ import annotations

from datetime import datetime, timezone
from uuid import uuid4

from specaudit.reasoning.bundle_rules import audit_qualification_bundle
from specaudit.reasoning.models import OptionalContext, QualificationBundle


def _ts() -> datetime:
    return datetime(2026, 3, 30, 12, 0, 0, tzinfo=timezone.utc)


def _bundle_no_license_one_id() -> QualificationBundle:
    """无 business_license 行；包内缺多类 P0 文档（仅 id_card）。"""
    return QualificationBundle(
        submission_id=str(uuid4()),
        extractions=[
            {
                "file_id": "id_1",
                "document_type": "id_card",
                "structured": {
                    "has_front": True,
                    "has_back": True,
                    "id_valid_until": "2099-12-31",
                },
            },
        ],
    )


def test_f_rsn_012_s1_lic_none_coverage_on_lists_doc_types_and_license() -> None:
    """#S1：显式 enable_package_coverage + p0_screening 时并列缺类与无执照。"""
    bundle = _bundle_no_license_one_id()
    ctx = OptionalContext(
        audit_as_of_date="2026-03-30",
        enable_package_coverage=True,
        coverage_profile="p0_screening",
    )
    out = audit_qualification_bundle(
        bundle,
        audit_id=uuid4(),
        checked_at=_ts(),
        optional_context=ctx,
    )
    codes = [h.code for h in (out.hard_missing or [])]
    assert "MISSING_BUSINESS_LICENSE" in codes
    assert any(c.startswith("MISSING_DOC_TYPE_") for c in codes)
    # 顺序：包级缺类在前，无执照在后（D-RSN-012）
    assert codes[-1] == "MISSING_BUSINESS_LICENSE"


def test_f_rsn_012_s2_p0_gate_skips_stage2_same_hard_missing() -> None:
    """#S2：与 S1 同构 + p0_gate；阶段 2 不跑，hard_missing 仍含并列缺类与无执照。"""
    bundle = _bundle_no_license_one_id()
    ctx = OptionalContext(
        audit_as_of_date="2026-03-30",
        enable_package_coverage=True,
        coverage_profile="p0_screening",
        audit_depth="p0_gate",
    )
    out = audit_qualification_bundle(
        bundle,
        audit_id=uuid4(),
        checked_at=_ts(),
        optional_context=ctx,
    )
    assert out.rule_violations is None
    codes = [h.code for h in (out.hard_missing or [])]
    assert "MISSING_BUSINESS_LICENSE" in codes
    assert any(c.startswith("MISSING_DOC_TYPE_") for c in codes)


def test_f_rsn_012_s3_default_no_coverage_only_missing_business_license() -> None:
    """#S3：默认（p1_full、未开 coverage）仅 MISSING_BUSINESS_LICENSE，不静默丢。"""
    bundle = _bundle_no_license_one_id()
    ctx = OptionalContext(audit_as_of_date="2026-03-30")
    out = audit_qualification_bundle(
        bundle,
        audit_id=uuid4(),
        checked_at=_ts(),
        optional_context=ctx,
    )
    codes = [h.code for h in (out.hard_missing or [])]
    assert codes == ["MISSING_BUSINESS_LICENSE"]
    assert not any(c.startswith("MISSING_DOC_TYPE_") for c in codes)


def test_f_rsn_012_p0_gate_implicit_package_screening_without_enable_flag() -> None:
    """策略 B：p0_gate 隐式包级 screening，无需 enable_package_coverage。"""
    bundle = _bundle_no_license_one_id()
    ctx = OptionalContext(
        audit_as_of_date="2026-03-30",
        audit_depth="p0_gate",
    )
    out = audit_qualification_bundle(
        bundle,
        audit_id=uuid4(),
        checked_at=_ts(),
        optional_context=ctx,
    )
    assert out.rule_violations is None
    codes = [h.code for h in (out.hard_missing or [])]
    assert "MISSING_BUSINESS_LICENSE" in codes
    assert any(c.startswith("MISSING_DOC_TYPE_") for c in codes)
