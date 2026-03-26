"""
F-ETL-002：qualification_submission → qualification_bundle。

per-file 输出 extraction_record：document_type + structured。
business_license 成功时 structured 满足 business_license_schema；
失败时 document_type=unknown，
structured.etl_error 为 error_envelope（不得伪造执照字段）。
非执照类 POV 以占位 structured 交付，待专项 schema 落地后替换。

宿主无法解析的 payload_ref 应由 resolve_payload 返回 None，
本模块映射为 ETL_PAYLOAD_UNREADABLE。
"""

from __future__ import annotations

from typing import Any, Callable, Literal

from specaudit.etl.catalog import DOCUMENT_TYPE_IDS
from specaudit.etl.error_envelope import build_error_envelope
from specaudit.etl.extract_license import extract_business_license
from specaudit.etl.sniff import effective_kind_for_vlm
from specaudit.etl.vlm import VlmExtractor

# error_codes.yaml
CODE_UNSUPPORTED = "ETL_UNSUPPORTED_MEDIA"
CODE_UNREADABLE = "ETL_PAYLOAD_UNREADABLE"

PayloadResolver = Callable[[dict[str, Any]], bytes | None]


def _stub_structured(document_type: str) -> dict[str, Any]:
    """非 business_license 专项 schema 未落地前的 POV 占位。

    additionalProperties 允许。
    """
    return {
        "extraction_confidence": 0.0,
        "stub": True,
        "pov_note": (
            f"document_type={document_type}: "
            "specialized JSON schema not implemented in POV; "
            "placeholder for Reasoning wiring."
        ),
    }


def _is_error_envelope(obj: dict[str, Any]) -> bool:
    return "code" in obj and "message" in obj


def extract_qualification_bundle(
    submission: dict[str, Any],
    *,
    resolve_payload: PayloadResolver,
    vlm: VlmExtractor | None = None,
) -> dict[str, Any]:
    """
    将材料包描述转为 qualification_bundle（extractions 与 files 顺序一致）。

    Parameters
    ----------
    submission:
        符合 qualification_submission.schema.json 的对象。
        不做 JSON Schema 校验，调用方负责。
    resolve_payload:
        解析单个 file 条目为字节；无法解析时返回 None（空字节视为不可读）。
    vlm:
        可选 VLM 客户端；默认与 extract_business_license 一致。
    """
    submission_id = submission["submission_id"]
    files: list[dict[str, Any]] = submission["files"]
    extractions: list[dict[str, Any]] = []

    for file_entry in files:
        extractions.append(
            _extract_one_file(file_entry, resolve_payload=resolve_payload, vlm=vlm)
        )

    return {"submission_id": submission_id, "extractions": extractions}


def _extract_one_file(
    file_entry: dict[str, Any],
    *,
    resolve_payload: PayloadResolver,
    vlm: VlmExtractor | None,
) -> dict[str, Any]:
    file_id = file_entry["file_id"]
    declared_kind = file_entry["kind"]

    payload: bytes | None
    try:
        payload = resolve_payload(file_entry)
    except Exception:  # noqa: BLE001 — 宿主解析异常视为不可读
        payload = None

    if payload is None:
        return _failed_record(
            file_id,
            build_error_envelope(
                CODE_UNREADABLE,
                "payload_ref 无法解析为字节或宿主解析失败",
                {"file_id": file_id, "source_hint": file_entry.get("source_hint")},
            ),
        )

    if len(payload) == 0:
        return _failed_record(
            file_id,
            build_error_envelope(
                CODE_UNREADABLE,
                "空 payload",
                {"file_id": file_id, "kind": declared_kind},
            ),
        )

    effective_kind, kind_warnings = effective_kind_for_vlm(declared_kind, payload)

    hint_raw = file_entry.get("document_type_hint")
    normalized = _normalize_hint(hint_raw)

    if normalized == "__invalid__":
        return _failed_record(
            file_id,
            build_error_envelope(
                CODE_UNSUPPORTED,
                "document_type_hint 不在 rule_catalog / extraction_record 枚举内",
                {"file_id": file_id, "document_type_hint": hint_raw},
            ),
            extra_warnings=kind_warnings,
        )

    target_type = normalized
    if target_type is None:
        if effective_kind in ("image", "pdf_page"):
            target_type = "business_license"
        else:
            rec = {
                "file_id": file_id,
                "document_type": "unknown",
                "structured": _stub_structured("unknown")
                | {
                    "message": (
                        "缺少 document_type_hint 且 kind 非 image/pdf_page，"
                        "无法默认执照路径"
                    ),
                },
            }
            if kind_warnings:
                rec["warnings"] = kind_warnings
            return rec

    assert target_type is not None

    if target_type == "business_license":
        out = extract_business_license(
            kind=effective_kind, payload=payload, vlm=vlm
        )
        if _is_error_envelope(out):
            rec = _failed_record(file_id, out, extra_warnings=kind_warnings)
            return rec
        rec = {
            "file_id": file_id,
            "document_type": "business_license",
            "structured": out,
        }
        if kind_warnings:
            rec["warnings"] = kind_warnings
        return rec

    if target_type in ("unknown", "other"):
        rec = {
            "file_id": file_id,
            "document_type": target_type,
            "structured": _stub_structured(target_type),
        }
        if kind_warnings:
            rec["warnings"] = kind_warnings
        return rec

    # 其余登记类型：尚无专项 schema，占位
    rec = {
        "file_id": file_id,
        "document_type": target_type,
        "structured": _stub_structured(target_type),
    }
    if kind_warnings:
        rec["warnings"] = kind_warnings
    return rec


def _normalize_hint(hint_raw: Any) -> str | None | Literal["__invalid__"]:
    if hint_raw is None:
        return None
    if isinstance(hint_raw, str) and not hint_raw.strip():
        return None
    if not isinstance(hint_raw, str):
        return "__invalid__"
    h = hint_raw.strip()
    if h not in DOCUMENT_TYPE_IDS:
        return "__invalid__"
    return h


def _failed_record(
    file_id: str,
    error: dict[str, Any],
    *,
    extra_warnings: list[str] | None = None,
) -> dict[str, Any]:
    rec: dict[str, Any] = {
        "file_id": file_id,
        "document_type": "unknown",
        "structured": {"etl_error": error},
    }
    w = list(extra_warnings or [])
    if w:
        rec["warnings"] = w
    return rec
