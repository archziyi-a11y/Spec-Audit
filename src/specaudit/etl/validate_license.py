"""将结构化结果校验为符合 business_license_schema.json。

D-POV-007 冻结子集；无额外 JSON Schema 依赖。
"""

from __future__ import annotations

import re
from datetime import date
from typing import Any

# 与 contract_docs/business_license_schema.json 中 pattern 一致
_USCC_PATTERN = re.compile(
    r"^[0-9A-HJ-NPQRTUWXY]{2}\d{6}[0-9A-HJ-NPQRTUWXY]{10}$",
)

_ALLOWED_DOCUMENT_TYPES = frozenset({"business_license", "unknown"})

ALLOWED_LICENSE_TOP_KEYS = frozenset(
    {
        "document_type",
        "unified_social_credit_code",
        "legal_name",
        "legal_representative",
        "registered_capital",
        "establishment_date",
        "business_address",
        "business_scope",
        "valid_until",
        "raw_fields",
        "extraction_confidence",
        "warnings",
    },
)

_ALLOWED_TOP_KEYS = ALLOWED_LICENSE_TOP_KEYS


def coerce_business_license_dict(data: dict[str, Any]) -> dict[str, Any]:
    """去掉模型多输出的键，避免 validate 因 additionalProperties 失败。"""
    if not isinstance(data, dict):
        return {}
    return {k: v for k, v in data.items() if k in _ALLOWED_TOP_KEYS}


class BusinessLicenseValidationError(ValueError):
    """结构化结果不满足 business_license_schema。"""


def validate_business_license(data: dict[str, Any]) -> None:
    """就地语义校验；通过则返回 None，否则抛 BusinessLicenseValidationError。"""
    if not isinstance(data, dict):
        raise BusinessLicenseValidationError("root must be object")

    unknown_keys = set(data) - _ALLOWED_TOP_KEYS
    if unknown_keys:
        raise BusinessLicenseValidationError(
            f"additionalProperties not allowed: {sorted(unknown_keys)}"
        )

    if "document_type" not in data or "extraction_confidence" not in data:
        raise BusinessLicenseValidationError(
            "missing required: document_type and/or extraction_confidence"
        )

    dt = data["document_type"]
    if not isinstance(dt, str) or dt not in _ALLOWED_DOCUMENT_TYPES:
        raise BusinessLicenseValidationError(
            "document_type must be business_license or unknown"
        )

    conf = data["extraction_confidence"]
    if not isinstance(conf, (int, float)) or conf < 0 or conf > 1:
        raise BusinessLicenseValidationError(
            "extraction_confidence must be number in [0,1]"
        )

    uscc = data.get("unified_social_credit_code")
    if uscc is not None:
        if not isinstance(uscc, str) or not _USCC_PATTERN.fullmatch(uscc):
            raise BusinessLicenseValidationError(
                "unified_social_credit_code pattern mismatch"
            )

    ed = data.get("establishment_date")
    if ed is not None:
        if not isinstance(ed, str):
            raise BusinessLicenseValidationError("establishment_date must be string")
        try:
            date.fromisoformat(ed)
        except ValueError as exc:
            raise BusinessLicenseValidationError(
                "establishment_date must be ISO date"
            ) from exc

    rf = data.get("raw_fields")
    if rf is not None:
        if not isinstance(rf, dict):
            raise BusinessLicenseValidationError("raw_fields must be object")
        for k, v in rf.items():
            if not isinstance(k, str) or not isinstance(v, str):
                raise BusinessLicenseValidationError(
                    "raw_fields must be string -> string"
                )

    warn = data.get("warnings")
    if warn is not None:
        if not isinstance(warn, list) or not all(isinstance(x, str) for x in warn):
            raise BusinessLicenseValidationError("warnings must be array of strings")

    for key in (
        "legal_name",
        "legal_representative",
        "registered_capital",
        "business_address",
        "business_scope",
        "valid_until",
    ):
        val = data.get(key)
        if val is not None and not isinstance(val, str):
            raise BusinessLicenseValidationError(f"{key} must be string when present")
