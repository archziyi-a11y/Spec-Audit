"""OpenAI 兼容 Chat Completions Vision：营业执照 + 多文档 structured 抽取。"""

from __future__ import annotations

import base64
import json
import re
from typing import Any

import httpx

from specaudit.etl.document_prompts import (
    DOCUMENT_TYPE_SYSTEM_SUFFIX,
    GENERIC_DOC_SYSTEM_PREFIX,
    LICENSE_SYSTEM,
)
from specaudit.etl.vlm import VlmExtractor, VlmRefusedError, VlmTimeoutError


def _strip_json_fence(text: str) -> str:
    s = text.strip()
    if s.startswith("```"):
        s = re.sub(r"^```\w*\s*", "", s)
        s = re.sub(r"\s*```$", "", s)
    return s.strip()


def _parse_json_object(text: str) -> dict[str, Any]:
    raw = _strip_json_fence(text)
    try:
        out = json.loads(raw)
    except json.JSONDecodeError as exc:
        raise VlmRefusedError(f"模型返回非合法 JSON: {exc}") from exc
    if not isinstance(out, dict):
        raise VlmRefusedError(f"JSON 根类型须为 object，实为 {type(out).__name__}")
    return out


class OpenAiVisionExtractor(VlmExtractor):
    """
    OpenAI 兼容接口（含国内中转：设置 SPECAUDIT_OPENAI_BASE_URL）。

    - `extract_license_fields`：营业执照 schema
    - `extract_document_structured`：rule_catalog 中非执照类型的结构化占位契约
    """

    def __init__(
        self,
        *,
        api_key: str,
        base_url: str = "https://api.openai.com/v1",
        model: str = "gpt-4o-mini",
        timeout_seconds: float = 120.0,
    ) -> None:
        self._api_key = api_key
        self._base_url = base_url.rstrip("/")
        self._model = model
        self._timeout = timeout_seconds

    @property
    def model_id(self) -> str:
        return self._model

    def extract_license_fields(
        self, image_bytes: bytes, *, mime: str | None
    ) -> dict[str, Any]:
        return self._vision_json(
            system=LICENSE_SYSTEM,
            user_text="请识别图中营业执照并输出 JSON。",
            image_bytes=image_bytes,
            mime=mime or "image/png",
        )

    def extract_document_structured(
        self,
        document_type: str,
        image_bytes: bytes,
        *,
        mime: str | None,
    ) -> dict[str, Any]:
        suffix = DOCUMENT_TYPE_SYSTEM_SUFFIX.get(document_type)
        if suffix is None:
            suffix = (
                f"声明类型为 `{document_type}`：请尽力提取关键字段，"
                "并给出 `extraction_confidence`（0~1）。"
            )
        system = f"{GENERIC_DOC_SYSTEM_PREFIX}\n{suffix}"
        user_text = f"document_type_hint={document_type}。请输出 JSON。"
        return self._vision_json(
            system=system,
            user_text=user_text,
            image_bytes=image_bytes,
            mime=mime or "image/png",
        )

    def _vision_json(
        self,
        *,
        system: str,
        user_text: str,
        image_bytes: bytes,
        mime: str,
    ) -> dict[str, Any]:
        b64 = base64.standard_b64encode(image_bytes).decode("ascii")
        data_url = f"data:{mime};base64,{b64}"
        url = f"{self._base_url}/chat/completions"
        payload: dict[str, Any] = {
            "model": self._model,
            "temperature": 0.1,
            "response_format": {"type": "json_object"},
            "messages": [
                {"role": "system", "content": system},
                {
                    "role": "user",
                    "content": [
                        {"type": "text", "text": user_text},
                        {
                            "type": "image_url",
                            "image_url": {"url": data_url, "detail": "high"},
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
        except json.JSONDecodeError as exc:
            raise VlmRefusedError(f"响应非 JSON: {r.text[:400]}") from exc

        try:
            content = body["choices"][0]["message"]["content"]
        except (KeyError, IndexError, TypeError) as exc:
            raise VlmRefusedError(f"响应结构异常: {body!r}") from exc

        if not isinstance(content, str):
            raise VlmRefusedError(f"content 非字符串: {type(content)}")

        return _parse_json_object(content)
