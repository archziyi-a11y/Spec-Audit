"""Skill JSON 请求模型（与 web.models 对齐；不 import web 以免加载 FastAPI app）。"""

from __future__ import annotations

from typing import Literal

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
