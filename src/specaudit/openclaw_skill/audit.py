"""Skill 入口：documents → ETL bundle → Reasoning（对齐 web JSON 审核路径）。"""

from __future__ import annotations

from typing import Any
from uuid import uuid4

from pydantic import ValidationError

from specaudit.etl import extract_qualification_bundle
from specaudit.openclaw_skill.errors import skill_error
from specaudit.openclaw_skill.skill_request import SkillAuditRequest
from specaudit.reasoning import audit_from_reasoning_input


def _json_request_to_submission(
    payload: SkillAuditRequest,
) -> tuple[dict[str, Any], dict[str, bytes]]:
    in_memory_payloads: dict[str, bytes] = {}
    files: list[dict[str, Any]] = []
    for idx, doc in enumerate(payload.documents):
        file_id = f"json-{idx + 1}"
        files.append(
            {
                "file_id": file_id,
                "kind": doc.kind,
                "payload_ref": doc.payload_ref,
                "source_hint": "json",
            }
        )
        if doc.payload_ref.startswith("inline://"):
            in_memory_payloads[file_id] = doc.payload_ref.removeprefix("inline://").encode(
                "utf-8"
            )
    return {"submission_id": str(uuid4()), "files": files}, in_memory_payloads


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

    try:
        bundle = extract_qualification_bundle(submission, resolve_payload=_resolver)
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
