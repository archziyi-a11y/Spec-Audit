"""从 Skill JSON（documents[]）构造 QualificationSubmission 与 inline 负载。

HTTP JSON 与 OpenClaw `audit_agent_qualifications` 共用，避免漂移。
"""

from __future__ import annotations

from typing import Any
from uuid import uuid4


def build_qualification_submission_from_skill_documents(
    documents: list[Any],
) -> tuple[dict[str, Any], dict[str, bytes]]:
    """documents 为 SkillDocumentItem 或同形对象（kind、payload_ref、可选 hint）。"""
    in_memory_payloads: dict[str, bytes] = {}
    files: list[dict[str, Any]] = []
    for idx, doc in enumerate(documents):
        file_id = f"json-{idx + 1}"
        payload_ref = doc.payload_ref
        entry: dict[str, Any] = {
            "file_id": file_id,
            "kind": doc.kind,
            "payload_ref": payload_ref,
        }
        if doc.document_type_hint is not None:
            entry["document_type_hint"] = doc.document_type_hint
        entry["source_hint"] = (
            doc.source_hint if doc.source_hint is not None else "json"
        )
        files.append(entry)
        if payload_ref.startswith("inline://"):
            in_memory_payloads[file_id] = payload_ref.removeprefix(
                "inline://"
            ).encode("utf-8")
    return {"submission_id": str(uuid4()), "files": files}, in_memory_payloads
