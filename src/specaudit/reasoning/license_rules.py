"""营业执照 structured_license 分支：硬缺失与 PLAN-3.2.1-2.1 等规则（POV）。"""

from __future__ import annotations

import re
from datetime import date, datetime
from typing import Literal
from uuid import UUID

from specaudit.reasoning.models import (
    AuditResult,
    BusinessLicense,
    HardMissingItem,
    OptionalContext,
    RuleViolation,
    audit_as_of_from_context,
)


def _parse_date_loose(s: str) -> date | None:
    s = s.strip()
    m = re.match(r"^(\d{4})-(\d{2})-(\d{2})$", s)
    if m:
        y, mo, d = int(m.group(1)), int(m.group(2)), int(m.group(3))
        return date(y, mo, d)
    m = re.match(r"^(\d{4})年(\d{1,2})月(\d{1,2})日$", s)
    if m:
        y, mo, d = int(m.group(1)), int(m.group(2)), int(m.group(3))
        return date(y, mo, d)
    return None


def validity_status(
    valid_until: str | None,
    *,
    as_of: date,
) -> tuple[Literal["ok", "invalid", "expired", "unparsed"], str | None]:
    """
    判断营业期限相对 as_of 的状态。
    「长期」「无固定期限」视为未过期。
    """
    if valid_until is None or not str(valid_until).strip():
        return "invalid", "missing valid_until"
    raw = str(valid_until).strip()
    if "长期" in raw or "无固定期限" in raw or raw.lower() in ("long", "permanent"):
        return "ok", None
    parsed = _parse_date_loose(raw)
    if parsed is None:
        return "unparsed", f"cannot parse valid_until: {raw!r}"
    if parsed < as_of:
        as_of_s = as_of.isoformat()
        return "expired", f"license expired on {parsed.isoformat()} (as_of {as_of_s})"
    return "ok", None


def audit_structured_license(
    lic: BusinessLicense,
    *,
    audit_id: UUID,
    checked_at: datetime,
    optional_context: OptionalContext | None,
) -> AuditResult:
    """对单执照 POV 审核：USCC、类型、有效期、置信度。"""
    as_of = audit_as_of_from_context(optional_context, checked_at)

    hard_missing: list[HardMissingItem] = []
    rule_violations: list[RuleViolation] = []

    if lic.document_type == "unknown":
        return AuditResult(
            audit_id=audit_id,
            verdict="needs_manual_review",
            checked_at=checked_at,
            rule_violations=[
                RuleViolation(
                    rule_id="PLAN-3.2.1-2.1",
                    message="营业执照文档类型未识别为 business_license，无法自动通过。",
                    severity="warning",
                )
            ],
            summary_for_operator="文档类型未识别为营业执照，请人工核对。",
        )

    if lic.unified_social_credit_code is None:
        hard_missing.append(
            HardMissingItem(
                code="MISSING_USCC",
                message="缺少统一社会信用代码",
                field="unified_social_credit_code",
            )
        )
        return AuditResult(
            audit_id=audit_id,
            verdict="fail",
            checked_at=checked_at,
            hard_missing=hard_missing,
            summary_for_operator="营业执照缺少统一社会信用代码，无法通过自动审核。",
        )

    if lic.extraction_confidence < 0.5:
        return AuditResult(
            audit_id=audit_id,
            verdict="needs_manual_review",
            checked_at=checked_at,
            rule_violations=[
                RuleViolation(
                    rule_id="PLAN-3.2.1-2.1",
                    message=f"抽取置信度过低（{lic.extraction_confidence:.2f}），建议人工复核。",
                    severity="warning",
                )
            ],
            summary_for_operator="执照字段抽取置信度偏低，请人工复核扫描质量与识别结果。",
        )

    status, reason = validity_status(lic.valid_until, as_of=as_of)
    if status == "invalid":
        hard_missing.append(
            HardMissingItem(
                code="MISSING_VALID_UNTIL",
                message="营业期限缺失或为空",
                field="valid_until",
            )
        )
        return AuditResult(
            audit_id=audit_id,
            verdict="fail",
            checked_at=checked_at,
            hard_missing=hard_missing,
            summary_for_operator="营业执照缺少营业期限信息，无法自动通过。",
        )
    if status == "unparsed":
        return AuditResult(
            audit_id=audit_id,
            verdict="needs_manual_review",
            checked_at=checked_at,
            rule_violations=[
                RuleViolation(
                    rule_id="PLAN-3.2-G2",
                    message=reason or "营业期限无法解析",
                    severity="warning",
                )
            ],
            summary_for_operator="营业期限无法解析为日期或标准表述，请人工核对。",
        )
    if status == "expired":
        rule_violations.append(
            RuleViolation(
                rule_id="PLAN-3.2-G2",
                message=reason or "营业执照已过期",
                severity="error",
            )
        )
        return AuditResult(
            audit_id=audit_id,
            verdict="fail",
            checked_at=checked_at,
            rule_violations=rule_violations,
            summary_for_operator="营业执照已超出有效期（相对审核基准日）。",
        )

    # pass
    return AuditResult(
        audit_id=audit_id,
        verdict="pass",
        checked_at=checked_at,
        summary_for_operator="营业执照关键字段齐全且在有效期内（POV 单执照规则）。",
    )
