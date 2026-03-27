"""视觉路由分类器：环境变量构造（默认 Stub）。"""

from __future__ import annotations

import os

from specaudit.etl.classifier import DocumentTypeClassifier, StubDocumentClassifier

_cached: DocumentTypeClassifier | None = None


def _truthy(name: str) -> bool:
    return os.environ.get(name, "").strip().lower() in ("1", "true", "yes", "on")


def _classifier_api_key() -> str | None:
    return (
        os.environ.get("SPECAUDIT_CLASSIFIER_OPENAI_API_KEY")
        or os.environ.get("SPECAUDIT_OPENAI_API_KEY")
        or os.environ.get("OPENAI_API_KEY")
        or None
    )


def build_document_classifier_from_env() -> DocumentTypeClassifier:
    """
    - ``SPECAUDIT_CLASSIFIER_ENABLED`` 为真且存在 API Key：返回
      :class:`OpenAiDocumentClassifier`。
    - 否则返回 :class:`StubDocumentClassifier`。
    """
    if not _truthy("SPECAUDIT_CLASSIFIER_ENABLED"):
        return StubDocumentClassifier()
    key = _classifier_api_key()
    if not key:
        raise ValueError(
            "已设置 SPECAUDIT_CLASSIFIER_ENABLED，但未找到 "
            "SPECAUDIT_CLASSIFIER_OPENAI_API_KEY / SPECAUDIT_OPENAI_API_KEY / "
            "OPENAI_API_KEY"
        )

    from specaudit.etl.classifier_openai import OpenAiDocumentClassifier

    base = os.environ.get(
        "SPECAUDIT_CLASSIFIER_OPENAI_BASE_URL",
        os.environ.get("SPECAUDIT_OPENAI_BASE_URL", "https://api.openai.com/v1"),
    )
    model = os.environ.get("SPECAUDIT_CLASSIFIER_MODEL", "gpt-4o-mini")
    timeout_s = float(os.environ.get("SPECAUDIT_CLASSIFIER_TIMEOUT_SECONDS", "60"))
    return OpenAiDocumentClassifier(
        api_key=key,
        base_url=base,
        model=model,
        timeout_seconds=timeout_s,
    )


def get_document_classifier() -> DocumentTypeClassifier:
    global _cached
    if _cached is None:
        _cached = build_document_classifier_from_env()
    return _cached


def reset_document_classifier_cache() -> None:
    global _cached
    _cached = None
