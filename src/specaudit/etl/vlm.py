"""VLM / 抽取后端协议与 POV 占位实现（可替换为真实供应商）。"""

from __future__ import annotations

from typing import Any, Protocol, runtime_checkable


@runtime_checkable
class VlmExtractor(Protocol):
    """栅格图像字节 -> 待校验的 business_license 字段字典。"""

    def extract_license_fields(
        self, image_bytes: bytes, *, mime: str | None
    ) -> dict[str, Any]:
        """实现须含 document_type、extraction_confidence；ETL 再做 schema 校验。"""
        ...


class StubVlmExtractor:
    """测试与本地演示用：返回固定合法结构（不调用外网）。"""

    def extract_license_fields(
        self, image_bytes: bytes, *, mime: str | None
    ) -> dict[str, Any]:
        _ = image_bytes, mime
        return {
            "document_type": "business_license",
            "unified_social_credit_code": "91110000MA0123456X",
            "legal_name": "POV 示例有限公司",
            "legal_representative": "示例法人",
            "establishment_date": "2020-01-15",
            # Stub：满足 validity_status，避免 MISSING_VALID_UNTIL
            "valid_until": "长期",
            "extraction_confidence": 0.92,
            "warnings": [],
        }


class VlmRefusedError(RuntimeError):
    """模型拒绝解析或版式不匹配（映射 ETL_EXTRACT_FAILED）。"""


class VlmTimeoutError(TimeoutError):
    """模型超时或限流（映射 ETL_VLM_TIMEOUT）。"""
