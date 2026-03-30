from __future__ import annotations

import json
from tempfile import TemporaryDirectory
from typing import Any

from fastapi import APIRouter, File, Form, Request, UploadFile
from pydantic import ValidationError

from specaudit.etl import extract_qualification_bundle
from specaudit.reasoning import audit_from_reasoning_input
from specaudit.reasoning.models import OptionalContext
from specaudit.skill_submission_build import (
    build_qualification_submission_from_skill_documents,
)
from specaudit.web.models import SkillAuditRequest, skill_error
from specaudit.web.zip_import import unpack_zip_to_submission

router = APIRouter(tags=["audit"])


def _json_request_to_submission(
    payload: SkillAuditRequest,
) -> tuple[dict[str, Any], dict[str, bytes]]:
    return build_qualification_submission_from_skill_documents(payload.documents)


@router.post("/v1/audit/qualifications")
async def audit_qualifications(
    request: Request,
    archive: UploadFile | None = File(default=None),
    optional_context: str | None = Form(default=None),
    locale: str | None = Form(default=None),
) -> dict[str, Any]:
    content_type = request.headers.get("content-type", "")

    if "multipart/form-data" in content_type:
        if archive is None:
            return skill_error("SKL_INVALID_REQUEST", "multipart 请求缺少 archive 字段")
        oc_dump: dict | None = None
        if optional_context:
            try:
                oc_raw = json.loads(optional_context)
            except json.JSONDecodeError:
                return skill_error(
                    "SKL_INVALID_REQUEST",
                    "optional_context 必须为 JSON 字符串",
                )
            try:
                oc_dump = OptionalContext.model_validate(oc_raw).model_dump(
                    exclude_none=True
                )
            except ValidationError as exc:
                return skill_error(
                    "SKL_INVALID_REQUEST",
                    "optional_context 字段不符合契约",
                    {"errors": exc.errors()},
                )
        zip_bytes = await archive.read()
        try:
            with TemporaryDirectory(prefix="specaudit-web-") as temp_dir:
                from pathlib import Path

                submission, resolver = unpack_zip_to_submission(
                    zip_bytes,
                    Path(temp_dir),
                )
                bundle = extract_qualification_bundle(
                    submission,
                    resolve_payload=resolver,
                    optional_context=oc_dump,
                )
        except ValueError as exc:
            return skill_error(
                "SKL_INVALID_REQUEST",
                "archive 非法或不符合约定",
                {"reason": str(exc)},
            )
        except Exception as exc:  # noqa: BLE001
            return skill_error(
                "SKL_INTERNAL",
                "zip 处理失败",
                {"reason": str(exc)},
            )

        reasoning_input: dict[str, Any] = {"qualification_bundle": bundle}
        if oc_dump is not None:
            reasoning_input["optional_context"] = oc_dump
        _ = locale

        return {"audit_result": audit_from_reasoning_input(reasoning_input)}

    try:
        body = await request.json()
    except Exception:  # noqa: BLE001
        return skill_error(
            "SKL_INVALID_REQUEST",
            "请求体必须是 multipart 或 application/json",
        )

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

    oc_json = (
        request_model.optional_context.model_dump(exclude_none=True)
        if request_model.optional_context
        else None
    )
    bundle = extract_qualification_bundle(
        submission,
        resolve_payload=_resolver,
        optional_context=oc_json,
    )
    reasoning_input_json: dict[str, Any] = {"qualification_bundle": bundle}
    if request_model.optional_context:
        reasoning_input_json["optional_context"] = request_model.optional_context
    return {"audit_result": audit_from_reasoning_input(reasoning_input_json)}

