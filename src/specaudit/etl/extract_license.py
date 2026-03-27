"""
营业执照（POV）：图像/文档字节 -> business_license_schema 字典，或 error_envelope。

失败语义与 contract_docs/error_codes.yaml、
qualification-pipeline.yaml 的 etl_error 分支一致。
外呼 VLM 超时/限流须映射为 ETL_VLM_TIMEOUT（D-POV-006：禁止静默当 pass）。
"""

from __future__ import annotations

from typing import Any

from specaudit.etl.error_envelope import build_error_envelope
from specaudit.etl.media import prepare_image_for_multimodal, rasterize_for_vlm
from specaudit.etl.validate_license import (
    BusinessLicenseValidationError,
    coerce_business_license_dict,
    validate_business_license,
)
from specaudit.etl.vlm import (
    StubVlmExtractor,
    VlmExtractor,
    VlmRefusedError,
    VlmTimeoutError,
)

# error_codes.yaml
ETL_EXTRACT_FAILED = "ETL_EXTRACT_FAILED"
ETL_VLM_TIMEOUT = "ETL_VLM_TIMEOUT"


def extract_business_license(
    *,
    kind: str,
    payload: bytes,
    vlm: VlmExtractor | None = None,
) -> dict[str, Any]:
    """
    POV 主入口：单文件 kind + 原始字节 ->
    structured_license 或 etl_error 形状的字典。

    错误时仅返回 error_envelope，不抛异常（便于 Skill 编排）。
    """
    client = vlm or StubVlmExtractor()

    png, err = rasterize_for_vlm(kind, payload)
    if err is not None:
        return err

    assert png is not None
    mm_image, mm_mime, _ = prepare_image_for_multimodal(png)
    try:
        raw = client.extract_license_fields(mm_image, mime=mm_mime)
    except VlmTimeoutError as exc:
        return build_error_envelope(
            ETL_VLM_TIMEOUT,
            "VLM 超时或限流",
            {"retryable": True, "detail": str(exc)},
        )
    except VlmRefusedError as exc:
        return build_error_envelope(
            ETL_EXTRACT_FAILED,
            "VLM 拒绝解析或版式不匹配",
            {"detail": str(exc)},
        )
    except Exception as exc:  # noqa: BLE001
        return build_error_envelope(
            ETL_EXTRACT_FAILED,
            "抽取阶段发生未分类错误",
            {"exception_type": type(exc).__name__},
        )

    if not isinstance(raw, dict):
        return build_error_envelope(
            ETL_EXTRACT_FAILED,
            "VLM 返回非对象",
            {"type": type(raw).__name__},
        )

    raw = coerce_business_license_dict(raw)

    try:
        validate_business_license(raw)
    except BusinessLicenseValidationError as exc:
        return build_error_envelope(
            ETL_EXTRACT_FAILED,
            "抽取结果不满足 business_license_schema",
            {"validation": str(exc)},
        )

    return raw
