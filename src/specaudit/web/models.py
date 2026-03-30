from __future__ import annotations

from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field

from specaudit.reasoning.models import OptionalContext


class SkillDocumentItem(BaseModel):
    model_config = ConfigDict(extra="forbid")

    kind: Literal["image", "pdf_page"]
    payload_ref: str
    document_type_hint: str | None = None
    source_hint: str | None = None


class SkillAuditRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    documents: list[SkillDocumentItem] = Field(min_length=1)
    locale: str = "zh-CN"
    optional_context: OptionalContext | None = None


def skill_error(
    code: str,
    message: str,
    details: dict[str, Any] | None = None,
) -> dict[str, Any]:
    payload: dict[str, Any] = {"code": code, "message": message}
    if details:
        payload["details"] = details
    return {"skill_error": payload}

