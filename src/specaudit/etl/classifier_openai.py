"""OpenAI 兼容 Chat Completions Vision：极简 JSON 分类（可用低成本 / Flash 类模型）。"""

from __future__ import annotations

import base64
import json
import re
from typing import Any

import httpx

from specaudit.etl.catalog import DOCUMENT_TYPE_IDS
from specaudit.etl.classifier import DocumentTypeClassifier
from specaudit.etl.classifier_json import coerce_classifier_json
from specaudit.etl.vlm import VlmRefusedError, VlmTimeoutError


def _strip_json_fence(text: str) -> str:
    s = text.strip()
    if s.startswith("```"):
        s = re.sub(r"^```\w*\s*", "", s)
        s = re.sub(r"\s*```$", "", s)
    return s.strip()


_CLASSIFIER_ALLOWED = ", ".join(sorted(DOCUMENT_TYPE_IDS))

_SYSTEM_FULL = (
    "你是资质材料分类器。只看图像类型，不要提取细粒度字段。"
    "仅输出一个 JSON 对象，键为 document_type 与 confidence。"
    f"document_type 必须是以下之一：{_CLASSIFIER_ALLOWED}；无法判断时用 unknown。"
    "confidence 为 0 到 1 的小数，表示你对 document_type 的把握。"
)


def _system_prompt_for_allowlist(allowed: frozenset[str]) -> str:
    if allowed == DOCUMENT_TYPE_IDS:
        return _SYSTEM_FULL
    allowed_s = ", ".join(sorted(allowed))
    return (
        "你是资质材料分类器。只看图像类型，不要提取细粒度字段。"
        "仅输出一个 JSON 对象，键为 document_type 与 confidence。"
        f"document_type 必须是以下之一：{allowed_s}；无法判断时用 unknown。"
        "confidence 为 0 到 1 的小数，表示你对 document_type 的把握。"
    )


class OpenAiDocumentClassifier(DocumentTypeClassifier):
    """与 OpenAiVisionExtractor 相同传输方式，建议用更小、更便宜的 vision 模型。"""

    def __init__(
        self,
        *,
        api_key: str,
        base_url: str = "https://api.openai.com/v1",
        model: str = "gpt-4o-mini",
        timeout_seconds: float = 60.0,
    ) -> None:
        self._api_key = api_key
        self._base_url = base_url.rstrip("/")
        self._model = model
        self._timeout = timeout_seconds

    @property
    def model_id(self) -> str:
        return self._model

    def classify(
        self,
        image_png: bytes,
        *,
        mime: str = "image/png",
        allowed_document_types: frozenset[str] | None = None,
        out_warnings: list[str] | None = None,
    ) -> tuple[str, float]:
        allow = (
            allowed_document_types
            if allowed_document_types is not None
            else DOCUMENT_TYPE_IDS
        )
        system = _system_prompt_for_allowlist(allow)
        b64 = base64.standard_b64encode(image_png).decode("ascii")
        data_url = f"data:{mime};base64,{b64}"
        url = f"{self._base_url}/chat/completions"
        payload: dict[str, Any] = {
            "model": self._model,
            "temperature": 0.0,
            "response_format": {"type": "json_object"},
            "messages": [
                {"role": "system", "content": system},
                {
                    "role": "user",
                    "content": [
                        {
                            "type": "text",
                            "text": "请分类该图像对应的 document_type。",
                        },
                        {
                            "type": "image_url",
                            "image_url": {"url": data_url, "detail": "low"},
                        },
                    ],
                },
            ],
        }
        headers = {
            "Authorization": f"Bearer {self._api_key}",
            "Content-Type": "application/json",
        }
        try:
            with httpx.Client(timeout=httpx.Timeout(self._timeout)) as client:
                r = client.post(url, json=payload, headers=headers)
        except httpx.TimeoutException as exc:
            raise VlmTimeoutError(str(exc)) from exc
        except httpx.RequestError as exc:
            raise VlmRefusedError(f"HTTP 请求失败: {exc}") from exc

        if r.status_code >= 500:
            raise VlmTimeoutError(f"服务端 {r.status_code}: {r.text[:500]}")
        if r.status_code >= 400:
            raise VlmRefusedError(f"客户端/鉴权 {r.status_code}: {r.text[:800]}")

        try:
            body = r.json()
            content = body["choices"][0]["message"]["content"]
        except (KeyError, IndexError, TypeError, json.JSONDecodeError) as exc:
            raise VlmRefusedError(f"分类响应异常: {r.text[:400]}") from exc

        if not isinstance(content, str):
            raise VlmRefusedError("content 非字符串")

        try:
            raw = json.loads(_strip_json_fence(content))
        except json.JSONDecodeError as exc:
            raise VlmRefusedError(f"分类 JSON 解析失败: {exc}") from exc
        if not isinstance(raw, dict):
            raise VlmRefusedError("分类 JSON 根须为 object")

        dt, c, cw = coerce_classifier_json(raw, allowed_document_types=allow)
        if out_warnings is not None:
            out_warnings.extend(cw)

        return dt, c
