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

可选视觉路由与云 OCR 协议（见 ``visual_routing``、``classifier_*``、``cloud_ocr``）。
说明见 ``docs/api/VLM_INTEGRATION.zh-CN.md`` 第 7 节。
"""

from __future__ import annotations

from specaudit.etl.bundle import extract_qualification_bundle
from specaudit.etl.catalog import DOCUMENT_TYPE_IDS
from specaudit.etl.classifier_factory import (
    get_document_classifier,
    reset_document_classifier_cache,
)
from specaudit.etl.cloud_ocr import (
    StructuredOcrClient,
    get_cloud_ocr_client,
    reset_cloud_ocr_cache,
)
from specaudit.etl.error_envelope import build_error_envelope
from specaudit.etl.extract_license import extract_business_license
from specaudit.etl.validate_license import (
    BusinessLicenseValidationError,
    coerce_business_license_dict,
    validate_business_license,
)
from specaudit.etl.visual_routing import merge_target_type_with_visual_route
from specaudit.etl.vlm import (
    StubVlmExtractor,
    VlmExtractor,
    VlmRefusedError,
    VlmTimeoutError,
)
from specaudit.etl.vlm_factory import get_vlm_extractor, reset_vlm_extractor_cache
from specaudit.etl.vlm_openai import OpenAiVisionExtractor

__all__ = [
    "DOCUMENT_TYPE_IDS",
    "BusinessLicenseValidationError",
    "StubVlmExtractor",
    "VlmExtractor",
    "VlmRefusedError",
    "VlmTimeoutError",
    "build_error_envelope",
    "coerce_business_license_dict",
    "extract_business_license",
    "extract_qualification_bundle",
    "get_cloud_ocr_client",
    "reset_cloud_ocr_cache",
    "get_document_classifier",
    "get_vlm_extractor",
    "merge_target_type_with_visual_route",
    "OpenAiVisionExtractor",
    "reset_document_classifier_cache",
    "reset_vlm_extractor_cache",
    "StructuredOcrClient",
    "validate_business_license",
]
