"""视觉分类器 JSON 输出：Schema 校验 + 窄域 allowlist 强制（F-ETL-011）。"""

from __future__ import annotations

from typing import Any

from specaudit.etl.catalog import DOCUMENT_TYPE_IDS

try:
    from jsonschema import Draft202012Validator
    from jsonschema.exceptions import ValidationError
except ImportError:  # pragma: no cover
    Draft202012Validator = None  # type: ignore[misc, assignment]
    ValidationError = Exception  # type: ignore[misc, assignment]

# 模型仅允许输出 document_type + confidence；额外键不拒绝（便于供应商扩展）
CLASSIFIER_RESPONSE_SCHEMA: dict[str, Any] = {
    "type": "object",
    "required": ["document_type", "confidence"],
    "properties": {
        "document_type": {"type": "string"},
        "confidence": {"type": "number"},
    },
    "additionalProperties": True,
}


def coerce_classifier_json(
    raw: dict[str, Any],
    *,
    allowed_document_types: frozenset[str],
) -> tuple[str, float, list[str]]:
    """
    校验根对象形状；``document_type`` 须在 ``allowed_document_types`` 内
    （通常已含 unknown）。
    非法或校验失败时回退 ``unknown`` 并返回告警字符串（不静默吞掉）。
    """
    warnings: list[str] = []
    if Draft202012Validator is not None:
        try:
            Draft202012Validator(CLASSIFIER_RESPONSE_SCHEMA).validate(raw)
        except ValidationError as exc:
            return (
                "unknown",
                0.0,
                [f"classifier_json_schema_reject:{type(exc).__name__}"],
            )

    dt_raw = raw.get("document_type", "unknown")
    if not isinstance(dt_raw, str):
        return "unknown", 0.0, ["classifier_json_invalid_document_type_type"]

    dt = dt_raw.strip()
    if dt not in DOCUMENT_TYPE_IDS:
        return "unknown", 0.0, ["classifier_json_document_type_not_in_catalog"]

    if dt not in allowed_document_types:
        return (
            "unknown",
            0.0,
            [
                "classifier_json_document_type_not_in_allowlist:"
                f"{dt} not in [{','.join(sorted(allowed_document_types))}]"
            ],
        )

    conf_raw = raw.get("confidence", 0.0)
    if isinstance(conf_raw, bool):
        c = 0.0
    elif isinstance(conf_raw, (int, float)):
        c = float(conf_raw)
    else:
        c = 0.0
    c = max(0.0, min(1.0, c))

    return dt, c, warnings
