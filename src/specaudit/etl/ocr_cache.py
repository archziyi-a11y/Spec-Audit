"""
OCR 缓存（POV 运行时、进程内）。

目标：避免对同一 payload 重复调用云 OCR。

Key 规则（F-ETL-012）：
    可选 ``namespace``（provider、API 版本、endpoint 等）+ ``stage`` + payload 哈希。
    未传 ``namespace`` 时保持历史形态 ``stage:hash``（兼容旧调用）。
"""

from __future__ import annotations

import hashlib
from typing import Any

_CACHE: dict[str, Any] = {}


def sha256_hex(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def make_cache_key(
    stage: str,
    payload: bytes,
    *,
    namespace: str | None = None,
) -> str:
    h = sha256_hex(payload)
    if namespace:
        return f"{namespace}:{stage}:{h}"
    return f"{stage}:{h}"


def get_cached(
    stage: str,
    payload: bytes,
    *,
    namespace: str | None = None,
) -> tuple[bool, Any]:
    key = make_cache_key(stage, payload, namespace=namespace)
    if key in _CACHE:
        return True, _CACHE[key]
    return False, None


def set_cached(
    stage: str,
    payload: bytes,
    value: Any,
    *,
    namespace: str | None = None,
) -> None:
    key = make_cache_key(stage, payload, namespace=namespace)
    _CACHE[key] = value


def reset_ocr_cache() -> None:
    """测试或热重载时清空缓存。"""
    _CACHE.clear()

