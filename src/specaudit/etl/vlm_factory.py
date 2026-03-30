"""根据环境变量构造 VLM 客户端（默认 Stub；启用 + API Key 后走 OpenAI 兼容接口）。"""

from __future__ import annotations

import os

from specaudit.etl.vlm import StubVlmExtractor, VlmExtractor

_cached: VlmExtractor | None = None


def _truthy(name: str) -> bool:
    return os.environ.get(name, "").strip().lower() in ("1", "true", "yes", "on")


def _api_key() -> str | None:
    return (
        os.environ.get("SPECAUDIT_OPENAI_API_KEY")
        or os.environ.get("OPENAI_API_KEY")
        or None
    )


def _vlm_base_url() -> str:
    """OpenAI 兼容 Base URL：显式 OPENAI 优先，其次硅基流动别名，最后官方默认。"""
    return (
        os.environ.get("SPECAUDIT_OPENAI_BASE_URL")
        or os.environ.get("SPECAUDIT_SILICONFLOW_BASE_URL")
        or "https://api.openai.com/v1"
    )


def build_vlm_extractor_from_env() -> VlmExtractor:
    """
    - 若 ``SPECAUDIT_VLM_ENABLED`` 为真 **且** 存在
      ``SPECAUDIT_OPENAI_API_KEY`` 或 ``OPENAI_API_KEY``：返回
      :class:`OpenAiVisionExtractor`。
    - 否则返回 :class:`StubVlmExtractor`（不访问外网）。

    环境变量（可选）：

    - ``SPECAUDIT_VLM_ENABLED`` — 必须为真才启用真实 VLM（避免误计费）。
    - ``SPECAUDIT_OPENAI_API_KEY`` / ``OPENAI_API_KEY``
    - ``SPECAUDIT_OPENAI_BASE_URL`` — 未设置时回退 ``SPECAUDIT_SILICONFLOW_BASE_URL``，
      再默认官方 ``https://api.openai.com/v1``。
    - ``SPECAUDIT_VLM_MODEL`` — 默认 ``gpt-4o-mini``（需支持 vision）。
    - ``SPECAUDIT_VLM_TIMEOUT_SECONDS`` — 默认 ``120``。
    """
    if not _truthy("SPECAUDIT_VLM_ENABLED"):
        return StubVlmExtractor()
    key = _api_key()
    if not key:
        raise ValueError(
            "已设置 SPECAUDIT_VLM_ENABLED，但未找到 "
            "SPECAUDIT_OPENAI_API_KEY 或 OPENAI_API_KEY"
        )

    from specaudit.etl.vlm_openai import OpenAiVisionExtractor

    base = _vlm_base_url()
    model = os.environ.get("SPECAUDIT_VLM_MODEL", "gpt-4o-mini")
    timeout_s = float(os.environ.get("SPECAUDIT_VLM_TIMEOUT_SECONDS", "120"))
    return OpenAiVisionExtractor(
        api_key=key,
        base_url=base,
        model=model,
        timeout_seconds=timeout_s,
    )


def get_vlm_extractor() -> VlmExtractor:
    """进程内单例，避免重复创建 HTTP 客户端配置。"""
    global _cached
    if _cached is None:
        _cached = build_vlm_extractor_from_env()
    return _cached


def reset_vlm_extractor_cache() -> None:
    """测试或热重载时清空缓存。"""
    global _cached
    _cached = None
