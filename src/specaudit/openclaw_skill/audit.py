"""Skill 入口：documents → ETL bundle → Reasoning（对齐 web JSON 审核路径）。"""

from __future__ import annotations

from typing import Any

from pydantic import ValidationError

from specaudit.etl import extract_qualification_bundle
from specaudit.openclaw_skill.errors import skill_error
from specaudit.openclaw_skill.skill_request import SkillAuditRequest
from specaudit.reasoning import audit_from_reasoning_input
from specaudit.skill_submission_build import (
    build_qualification_submission_from_skill_documents,
)


def _json_request_to_submission(
    payload: SkillAuditRequest,
) -> tuple[dict[str, Any], dict[str, bytes]]:
    return build_qualification_submission_from_skill_documents(payload.documents)


def audit_agent_qualifications(
    *,
    documents: list[dict[str, Any]],
    locale: str = "zh-CN",
    optional_context: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """
    Skill 表面入口（见 ``openclaw_skill_surface.yaml``）。

    返回 ``{"audit_result": ...}`` 或 ``{"skill_error": ...}``，二者互斥。
    """
    body: dict[str, Any] = {"documents": documents, "locale": locale}
    if optional_context is not None:
        body["optional_context"] = optional_context

    try:
        request_model = SkillAuditRequest.model_validate(body)
    except ValidationError as exc:
        return skill_error(
            "SKL_INVALID_REQUEST",
            "JSON 请求字段不符合契约",
            {"errors": exc.errors()},
        )

    submission, in_memory_payloads = _json_request_to_submission(request_model)

    def _resolver(file_entry: dict[str, Any]) -> bytes | None:
        return in_memory_payloads.get(file_entry["file_id"])

    oc_dump = (
        request_model.optional_context.model_dump(exclude_none=True)
        if request_model.optional_context
        else None
    )
    try:
        bundle = extract_qualification_bundle(
            submission,
            resolve_payload=_resolver,
            optional_context=oc_dump,
        )
    except Exception as exc:  # noqa: BLE001 — 编排级失败
        return skill_error(
            "SKL_INTERNAL",
            "资质材料提取失败",
            {"reason": str(exc)},
        )

    reasoning_input_json: dict[str, Any] = {"qualification_bundle": bundle}
    if request_model.optional_context:
        reasoning_input_json["optional_context"] = request_model.optional_context

    try:
        audit_result = audit_from_reasoning_input(reasoning_input_json)
    except Exception as exc:  # noqa: BLE001
        return skill_error(
            "SKL_INTERNAL",
            "审核推理失败",
            {"reason": str(exc)},
        )

    return {"audit_result": audit_result}
