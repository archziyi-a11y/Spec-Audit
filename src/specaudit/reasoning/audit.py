"""无状态推理入口：reasoning_input → audit_result（JSON 可序列化 dict）。"""

from __future__ import annotations

from datetime import datetime
from typing import Any, Mapping
from uuid import UUID, uuid4

from pydantic import ValidationError

from specaudit.reasoning.bundle_rules import (
    _audit_depth,
    audit_qualification_bundle,
)
from specaudit.reasoning.etl_error_mapping import (
    audit_result_for_ambiguous_root,
    audit_result_for_invalid_reasoning_input,
    map_etl_error_to_audit_result,
)
from specaudit.reasoning.license_rules import audit_structured_license
from specaudit.reasoning.models import (
    AuditResult,
    ReasoningInputEtlError,
    ReasoningInputQualificationBundle,
    ReasoningInputStructuredLicense,
    utc_now,
)

ReasoningRoot = (
    ReasoningInputQualificationBundle
    | ReasoningInputStructuredLicense
    | ReasoningInputEtlError
)


def _parse_root(data: Mapping[str, Any]) -> ReasoningRoot:
    keys = set(data.keys())
    qb = {"qualification_bundle"}
    qb_ctx = {"qualification_bundle", "optional_context"}
    sl = {"structured_license"}
    sl_ctx = {"structured_license", "optional_context"}
    ee = {"etl_error"}
    ee_ctx = {"etl_error", "optional_context"}
    if keys == qb or keys == qb_ctx:
        return ReasoningInputQualificationBundle.model_validate(data)
    if keys == sl or keys == sl_ctx:
        return ReasoningInputStructuredLicense.model_validate(data)
    if keys == ee or keys == ee_ctx:
        return ReasoningInputEtlError.model_validate(data)
    raise ValueError("ambiguous_or_invalid_branch")


def _audit_result_to_json_dict(result: AuditResult) -> dict[str, Any]:
    return result.model_dump(mode="json", exclude_none=False)


def audit_from_reasoning_input(
    data: Mapping[str, Any],
    *,
    audit_id: UUID | None = None,
    checked_at: datetime | None = None,
) -> dict[str, Any]:
    """
    纯函数 API：校验 reasoning_input 一分支，产出符合 audit_result_schema 的对象。

    - qualification_bundle：F-RSN-001 stub → needs_manual_review
      （F-RSN-002：bundle 主路径已启用，按 rule_catalog 与 §3.2.1 分层校验）
    - structured_license：POV 执照规则（PLAN-3.2-G2 / PLAN-3.2.1-2.1）
    - etl_error：按 pipeline error_policy 映射为 audit_result
    """
    aid = audit_id or uuid4()
    ts = checked_at if checked_at is not None else utc_now()

    try:
        root = _parse_root(data)
    except ValidationError as e:
        return _audit_result_to_json_dict(
            audit_result_for_invalid_reasoning_input(e, audit_id=aid, checked_at=ts)
        )
    except ValueError:
        return _audit_result_to_json_dict(
            audit_result_for_ambiguous_root(aid, ts)
        )

    if isinstance(root, ReasoningInputQualificationBundle):
        out = audit_qualification_bundle(
            root.qualification_bundle,
            audit_id=aid,
            checked_at=ts,
            optional_context=root.optional_context,
        )
        return _audit_result_to_json_dict(out)

    if isinstance(root, ReasoningInputStructuredLicense):
        out = audit_structured_license(
            root.structured_license,
            audit_id=aid,
            checked_at=ts,
            optional_context=root.optional_context,
            audit_depth=_audit_depth(root.optional_context),
        )
        return _audit_result_to_json_dict(out)

    # etl_error
    assert isinstance(root, ReasoningInputEtlError)
    out = map_etl_error_to_audit_result(
        root.etl_error,
        audit_id=aid,
        checked_at=ts,
    )
    return _audit_result_to_json_dict(out)
