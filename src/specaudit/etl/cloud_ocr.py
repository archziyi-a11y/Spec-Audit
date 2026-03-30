"""垂直 OCR（阿里云等）扩展点：深度解析卡证字段；与 VLM 并行，由 bundle 择优。"""

from __future__ import annotations

import os
from typing import Any, Protocol, runtime_checkable

_cached_client: Any | None = None
_cache_loaded = False

_cached_general_client: Any | None = None
_general_cache_loaded = False


def _truthy(name: str) -> bool:
    return os.environ.get(name, "").strip().lower() in ("1", "true", "yes", "on")


@runtime_checkable
class StructuredOcrClient(Protocol):
    """
    返回 ``None`` 表示未实现或调用失败，bundle **回退** VLM / Stub。

    实现类：:class:`specaudit.etl.aliyun_ocr.AliyunStructuredOcrClient`
    """

    def extract_business_license(self, image_bytes: bytes) -> dict[str, Any] | None:
        ...

    def extract_id_card(self, image_bytes: bytes) -> dict[str, Any] | None:
        ...

    def extract_property_rights(self, image_bytes: bytes) -> dict[str, Any] | None:
        ...


@runtime_checkable
class GeneralOcrClient(Protocol):
    """通用 OCR（用于 Route 层 hint 获取）。"""

    def extract_general_text(self, image_bytes: bytes) -> str | None:
        ...


def get_cloud_ocr_client() -> StructuredOcrClient | None:
    """
    当 ``SPECAUDIT_ALIYUN_OCR_ENABLED`` 为真且已配置 ``ALIBABA_CLOUD_ACCESS_KEY_*``、
    并已安装 ``alibabacloud-ocr-api20210707`` 时，返回阿里云客户端；否则 ``None``。
    """
    global _cached_client, _cache_loaded
    if _cache_loaded:
        return _cached_client
    _cache_loaded = True
    if not _truthy("SPECAUDIT_ALIYUN_OCR_ENABLED"):
        _cached_client = None
        return None
    from specaudit.etl.aliyun_ocr import AliyunStructuredOcrClient

    _cached_client = AliyunStructuredOcrClient.try_from_env()
    return _cached_client


def get_general_ocr_client() -> GeneralOcrClient | None:
    """
    返回通用 OCR 客户端（阿里云优先）。

    规则：
    - 复用 `SPECAUDIT_ALIYUN_OCR_ENABLED`
      （POV：若启用结构化 OCR，也允许用于 Route hint）
    - 未启用/未配置/未安装 SDK：返回 None（Route 层会跳过）
    """
    global _cached_general_client, _general_cache_loaded
    if _general_cache_loaded:
        return _cached_general_client
    _general_cache_loaded = True

    if not _truthy("SPECAUDIT_ALIYUN_OCR_ENABLED"):
        _cached_general_client = None
        return None

    from specaudit.etl.aliyun_ocr import AliyunGeneralOcrClient

    _cached_general_client = AliyunGeneralOcrClient.try_from_env()
    return _cached_general_client


def reset_cloud_ocr_cache() -> None:
    """测试或热重载时清空缓存。"""
    global _cached_client, _cache_loaded, _cached_general_client, _general_cache_loaded
    _cached_client = None
    _cache_loaded = False

    _cached_general_client = None
    _general_cache_loaded = False


def structured_ocr_cache_namespace(client: StructuredOcrClient) -> str:
    """供 ``ocr_cache`` 隔离不同云厂商 / endpoint / 版本，避免混用进程内缓存。"""
    fn = getattr(client, "ocr_cache_namespace", None)
    if callable(fn):
        return str(fn())
    return "structured:unknown"


def general_ocr_cache_namespace(client: GeneralOcrClient) -> str:
    fn = getattr(client, "ocr_cache_namespace", None)
    if callable(fn):
        return str(fn())
    return "general:unknown"
