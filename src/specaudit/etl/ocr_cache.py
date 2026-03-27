"""
OCR 缓存（POV 运行时、进程内）。

目标：避免对同一 payload 重复调用云 OCR。

Key 规则（与任务要求对齐）：
    sha256(payload) + stage
"""

from __future__ import annotations

import hashlib
from typing import Any

_CACHE: dict[str, Any] = {}


def sha256_hex(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def make_cache_key(stage: str, payload: bytes) -> str:
    return f"{stage}:{sha256_hex(payload)}"


def get_cached(stage: str, payload: bytes) -> tuple[bool, Any]:
    key = make_cache_key(stage, payload)
    if key in _CACHE:
        return True, _CACHE[key]
    return False, None


def set_cached(stage: str, payload: bytes, value: Any) -> None:
    key = make_cache_key(stage, payload)
    _CACHE[key] = value


def reset_ocr_cache() -> None:
    """测试或热重载时清空缓存。"""
    _CACHE.clear()

