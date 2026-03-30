"""轻量级文档类型分类器（视觉路由）：仅输出 document_type 标签 + 置信度。"""

from __future__ import annotations

from typing import Protocol, runtime_checkable


@runtime_checkable
class DocumentTypeClassifier(Protocol):
    """输入栅格 PNG，输出 rule_catalog 中的 document_type 或 unknown。"""

    def classify(
        self,
        image_png: bytes,
        *,
        mime: str = "image/png",
        allowed_document_types: frozenset[str] | None = None,
        out_warnings: list[str] | None = None,
    ) -> tuple[str, float]:
        """返回 ``(document_type_id, confidence)``，confidence 为 0~1。

        ``allowed_document_types`` / ``out_warnings`` 为 F-ETL-011 窄域与可观测；
        Stub 可忽略。
        """
        ...


class StubDocumentClassifier:
    """不访问外网；始终视为无法分类。"""

    def classify(
        self,
        image_png: bytes,
        *,
        mime: str = "image/png",
        allowed_document_types: frozenset[str] | None = None,
        out_warnings: list[str] | None = None,
    ) -> tuple[str, float]:
        _ = image_png, mime, allowed_document_types, out_warnings
        return "unknown", 0.0
