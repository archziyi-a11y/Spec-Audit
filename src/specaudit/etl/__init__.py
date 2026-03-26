"""
ETL：资质材料解析与结构化抽取。

POV 单执照路径（F-ETL-001）：`extract_business_license` 接受 ``kind`` + ``payload``，
成功时返回符合 ``contract_docs/business_license_schema.json`` 的对象；
失败时返回 ``contract_docs/error_envelope.schema.json`` 形状的字典（不得伪造执照字段）。

材料包（F-ETL-002）：`extract_qualification_bundle` 将 ``qualification_submission`` 转为
``qualification_bundle``；``document_type`` 枚举与
``contract_docs/rule_catalog.yaml`` / ``extraction_record.schema.json`` 对齐；
执照类 structured 满足 ``business_license_schema``。

VLM 默认使用 `StubVlmExtractor`；生产环境注入实现 `VlmExtractor` 的客户端。
超时/限流必须映射为 ``ETL_VLM_TIMEOUT``，禁止静默当通过。
"""

from __future__ import annotations

from specaudit.etl.bundle import extract_qualification_bundle
from specaudit.etl.catalog import DOCUMENT_TYPE_IDS
from specaudit.etl.error_envelope import build_error_envelope
from specaudit.etl.extract_license import extract_business_license
from specaudit.etl.validate_license import (
    BusinessLicenseValidationError,
    validate_business_license,
)
from specaudit.etl.vlm import (
    StubVlmExtractor,
    VlmExtractor,
    VlmRefusedError,
    VlmTimeoutError,
)

__all__ = [
    "DOCUMENT_TYPE_IDS",
    "BusinessLicenseValidationError",
    "StubVlmExtractor",
    "VlmExtractor",
    "VlmRefusedError",
    "VlmTimeoutError",
    "build_error_envelope",
    "extract_business_license",
    "extract_qualification_bundle",
    "validate_business_license",
]
