"""将 etl_error（error_envelope）映射为 audit_result。

对齐 qualification-pipeline.yaml 中 error_policy。
"""

from __future__ import annotations

from datetime import datetime
from typing import Any
from uuid import UUID

from pydantic import ValidationError

from specaudit.reasoning.models import (
    AuditResult,
    ErrorEnvelope,
    HardMissingItem,
    RuleViolation,
)


def _expand_hard_missing_from_etl_per_file_errors(
    envelope: ErrorEnvelope,
    details: dict[str, Any],
    *,
    default_hm_code: str,
) -> list[HardMissingItem] | None:
    """``details.etl_per_file_errors`` 至少两条有效子诊断时展开为多条 ``hard_missing``。

    子项为 ``dict`` 且须非空 ``message``；可选 ``code`` 覆盖 ``default_hm_code``。
    首条 ``details`` 带完整 ``etl_per_file_errors``，兼容只读 ``hard_missing[0]``。
    """
    raw = details.get("etl_per_file_errors")
    if not isinstance(raw, list) or len(raw) < 2:
        return None
    out: list[HardMissingItem] = []
    parent_code = envelope.code
    first_out = True
    for idx, sub in enumerate(raw):
        if not isinstance(sub, dict):
            continue
        msg = sub.get("message")
        if not isinstance(msg, str) or not msg.strip():
            continue
        hm_code = default_hm_code
        sc = sub.get("code")
        if isinstance(sc, str) and sc.strip():
            hm_code = sc.strip()
        item_details: dict[str, Any] = {
            "etl_code": parent_code,
            "etl_per_file_index": idx,
        }
        if first_out:
            item_details["etl_per_file_errors"] = list(raw)
            first_out = False
        for k, v in sub.items():
            if k in ("message", "code"):
                continue
            item_details[k] = v
        out.append(
            HardMissingItem(code=hm_code, message=msg.strip(), details=item_details)
        )
    if len(out) < 2:
        return None
    return out


def map_etl_error_to_audit_result(
    envelope: ErrorEnvelope,
    *,
    audit_id: UUID,
    checked_at: datetime,
) -> AuditResult:
    """
    ETL 失败分支：不伪造业务字段；用 hard_missing / rule_violations 承载可解释原因。
    与 error_codes.yaml 中 ETL_* 码对齐。
    """
    code = envelope.code
    details: dict[str, Any] = dict(envelope.details or {})
    details.setdefault("etl_code", code)

    # 默认可重试 / 抽取类 → 人工复核；明确不可恢复输入类 → fail
    if code == "ETL_UNSUPPORTED_MEDIA":
        return AuditResult(
            audit_id=audit_id,
            verdict="fail",
            checked_at=checked_at,
            rule_violations=[
                RuleViolation(
                    rule_id="PLAN-3.2.1-2.1",
                    message=envelope.message,
                    severity="error",
                )
            ],
            summary_for_operator="媒体类型不支持，无法完成资质抽取。",
        )

    if code == "ETL_PAYLOAD_UNREADABLE":
        expanded = _expand_hard_missing_from_etl_per_file_errors(
            envelope,
            details,
            default_hm_code="DOC_TYPE_UNKNOWN",
        )
        if expanded is not None:
            return AuditResult(
                audit_id=audit_id,
                verdict="fail",
                checked_at=checked_at,
                hard_missing=expanded,
                summary_for_operator=(
                    "材料不可读或无法解析（多文件），见各 hard_missing 项。"
                ),
            )
        return AuditResult(
            audit_id=audit_id,
            verdict="fail",
            checked_at=checked_at,
            hard_missing=[
                HardMissingItem(
                    code="DOC_TYPE_UNKNOWN",
                    message=envelope.message,
                    details=details,
                )
            ],
            summary_for_operator="材料不可读或无法解析为有效图像/PDF。",
        )

    if code in ("ETL_EXTRACT_FAILED", "ETL_VLM_TIMEOUT"):
        expanded = _expand_hard_missing_from_etl_per_file_errors(
            envelope,
            details,
            default_hm_code="ILLEGIBLE_SCAN",
        )
        if expanded is not None:
            return AuditResult(
                audit_id=audit_id,
                verdict="needs_manual_review",
                checked_at=checked_at,
                hard_missing=expanded,
                summary_for_operator=(
                    "抽取失败（多文件），见各 hard_missing 项。"
                    if code == "ETL_EXTRACT_FAILED"
                    else "模型侧超时或限流（多文件），见各 hard_missing 项。"
                ),
            )
        return AuditResult(
            audit_id=audit_id,
            verdict="needs_manual_review",
            checked_at=checked_at,
            hard_missing=[
                HardMissingItem(
                    code="ILLEGIBLE_SCAN",
                    message=envelope.message,
                    details=details,
                )
            ],
            summary_for_operator=(
                "抽取失败，需人工复核材料清晰度或版式。"
                if code == "ETL_EXTRACT_FAILED"
                else "模型侧超时或限流，建议稍后重试或人工处理。"
            ),
        )

    # 未知 ETL 码：保守映射为人工复核
    expanded = _expand_hard_missing_from_etl_per_file_errors(
        envelope,
        details,
        default_hm_code="ILLEGIBLE_SCAN",
    )
    if expanded is not None:
        return AuditResult(
            audit_id=audit_id,
            verdict="needs_manual_review",
            checked_at=checked_at,
            hard_missing=expanded,
            summary_for_operator="上游 ETL 报错（多文件），见各 hard_missing 项。",
        )
    return AuditResult(
        audit_id=audit_id,
        verdict="needs_manual_review",
        checked_at=checked_at,
        hard_missing=[
            HardMissingItem(
                code="ILLEGIBLE_SCAN",
                message=envelope.message,
                details=details,
            )
        ],
        summary_for_operator="上游 ETL 报错，已记录错误码，请人工复核。",
    )


def audit_result_for_invalid_reasoning_input(
    err: ValidationError,
    *,
    audit_id: UUID,
    checked_at: datetime,
) -> AuditResult:
    """RSN_INVALID_INPUT：入参与 reasoning_input 契约不一致。"""
    return AuditResult(
        audit_id=audit_id,
        verdict="needs_manual_review",
        checked_at=checked_at,
        rule_violations=[
            RuleViolation(
                rule_id="RSN-INVALID-INPUT",
                message=f"reasoning_input 校验失败: {err!s}",
                severity="error",
            )
        ],
        summary_for_operator=(
            "推理入参不符合契约，请检查 structured_license / "
            "etl_error 等分支字段。"
        ),
    )


def audit_result_for_ambiguous_root(
    audit_id: UUID,
    checked_at: datetime,
) -> AuditResult:
    """互斥字段同时出现或缺少主分支。"""
    return AuditResult(
        audit_id=audit_id,
        verdict="needs_manual_review",
        checked_at=checked_at,
        rule_violations=[
            RuleViolation(
                rule_id="RSN-INVALID-INPUT",
                message=(
                    "reasoning_input 必须且仅能包含 qualification_bundle、"
                    "structured_license、etl_error 三者之一。"
                ),
                severity="error",
            )
        ],
        summary_for_operator="推理入参分支不明确，请只提交一种主路径。",
    )
