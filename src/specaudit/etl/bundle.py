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

from dataclasses import dataclass
from typing import Any, Callable, Literal

from specaudit.etl.catalog import DOCUMENT_TYPE_IDS
from specaudit.etl.cloud_ocr import get_cloud_ocr_client, get_general_ocr_client
from specaudit.etl.error_envelope import build_error_envelope
from specaudit.etl.extract_financial_statement_xlsx import (
    FinancialStatementXlsxParse,
    parse_financial_statement_xlsx,
)
from specaudit.etl.extract_license import extract_business_license
from specaudit.etl.media import prepare_image_for_multimodal, rasterize_for_vlm
from specaudit.etl.ocr_cache import get_cached, set_cached
from specaudit.etl.route_strategy import get_route_strategy
from specaudit.etl.sniff import effective_kind_for_vlm
from specaudit.etl.visual_routing import merge_target_type_with_visual_route
from specaudit.etl.vlm import (
    StubVlmExtractor,
    VlmExtractor,
    VlmRefusedError,
    VlmTimeoutError,
)
from specaudit.etl.vlm_factory import get_vlm_extractor

# error_codes.yaml
CODE_UNSUPPORTED = "ETL_UNSUPPORTED_MEDIA"
CODE_UNREADABLE = "ETL_PAYLOAD_UNREADABLE"

PayloadResolver = Callable[[dict[str, Any]], bytes | None]


def _stub_structured(
    document_type: str, *, extraction_confidence: float = 0.0
) -> dict[str, Any]:
    """非 business_license 专项 schema 未落地前的 POV 占位。

    additionalProperties 允许。
    """
    return {
        "extraction_confidence": extraction_confidence,
        "stub": True,
        "pov_note": (
            f"document_type={document_type}: "
            "specialized JSON schema not implemented in POV; "
            "placeholder for Reasoning wiring."
        ),
    }


def _is_error_envelope(obj: dict[str, Any]) -> bool:
    return "code" in obj and "message" in obj


@dataclass(frozen=True)
class RouteResult:
    file_id: str
    effective_kind: str
    resolved_document_type: str
    source_hint: str | None
    route_confidence: float
    hint_provenance: str
    warnings: list[str]


def _guess_document_type_from_general_text(
    text: str, *, matched_conf: float
) -> tuple[str | None, float, list[str]]:
    """
    从通用 OCR 文本中猜测 document_type_hint（仅用于 Route hint）。

    说明：POV 关键词启发式；若无法匹配返回 None。
    """

    t = text.replace("\n", " ").strip()
    if not t:
        return None, 0.0, ["generic_ocr_empty_text"]

    # 过于严格会误杀，所以先只做“包含关键字”的宽松判断
    if any(k in t for k in ("营业执照", "统一社会信用代码", "社会信用代码")):
        return (
            "business_license",
            matched_conf,
            ["route_hint:generic_ocr:business_license"],
        )

    if "身份证" in t:
        return "id_card", matched_conf, ["route_hint:generic_ocr:id_card"]

    if any(k in t for k in ("产权", "不动产", "房产证", "不动产权证")):
        return (
            "property_rights",
            matched_conf,
            ["route_hint:generic_ocr:property_rights"],
        )

    return None, 0.0, ["generic_ocr_no_doc_hint_match"]


def _route_one_file(
    *,
    file_entry: dict[str, Any],
    file_id: str,
    payload: bytes,
    effective_kind: str,
    normalized_hint: str | None,
    kind_warnings: list[str],
) -> RouteResult:
    strategy = get_route_strategy()

    warnings = list(kind_warnings)
    resolved: str | None = normalized_hint
    route_confidence = 1.0 if resolved else 0.0
    hint_provenance = "path_hint" if resolved else "unknown"

    # Step 1: 通用 OCR（可选）补全 hint（只用于 Route）
    if resolved is None and effective_kind in ("image", "pdf_page"):
        ocr = get_general_ocr_client()
        if ocr is not None:
            png_bl, err = rasterize_for_vlm(effective_kind, payload)
            if err is None and png_bl is not None:
                stage = "route_generic_ocr_text"
                hit, cached_text = get_cached(stage, payload)
                if hit:
                    text = cached_text
                    warnings.append("generic_ocr_cache_hit")
                else:
                    text = ocr.extract_general_text(png_bl)
                    set_cached(stage, payload, text)
                if isinstance(text, str) and text.strip():
                    matched_conf = float(
                        strategy["generic_ocr_hint_optional"][
                            "confidence_matched"
                        ]
                    )
                    matched_doc, conf, ws = _guess_document_type_from_general_text(
                        text, matched_conf=matched_conf
                    )
                    warnings.extend(ws)
                    if matched_doc is not None:
                        resolved = matched_doc
                        route_confidence = conf
                        hint_provenance = "generic_ocr"
                else:
                    warnings.append("generic_ocr_no_text")
            else:
                warnings.append("generic_ocr_rasterize_failed")
        else:
            warnings.append("generic_ocr_skipped")

    # Step 2: 视觉分类器（可选）与路径 hint 合并
    merged, ws = merge_target_type_with_visual_route(resolved, effective_kind, payload)
    warnings.extend(ws)
    if merged is not None and merged != resolved:
        resolved = merged
        hint_provenance = "visual_classifier"
        # 仅作 Route 输出占位置信度
        route_confidence = 0.7 if merged != "unknown" else 0.2

    # Step 3: 无 hint 回退（弱化 business_license 默认）
    if resolved is None:
        fallback_doc = str(strategy["no_hint_fallback"]["document_type"])
        fallback_conf = float(strategy["no_hint_fallback"]["route_confidence"])
        resolved = fallback_doc
        route_confidence = fallback_conf
        hint_provenance = "no_hint_fallback"
        warnings.append("route_no_hint_fallback")

    assert resolved in DOCUMENT_TYPE_IDS
    return RouteResult(
        file_id=file_id,
        effective_kind=effective_kind,
        resolved_document_type=resolved,
        source_hint=file_entry.get("source_hint"),
        route_confidence=route_confidence,
        hint_provenance=hint_provenance,
        warnings=warnings,
    )


def _extract_by_route(
    route: RouteResult, *, payload: bytes, vlm: VlmExtractor | None
) -> dict[str, Any]:
    file_id = route.file_id
    effective_kind = route.effective_kind
    target_type = route.resolved_document_type
    kind_warnings = route.warnings

    if target_type == "business_license":
        fallback_warnings: list[str] = []
        ocr = get_cloud_ocr_client()
        if ocr is not None and effective_kind in ("image", "pdf_page"):
            png_bl, err_bl = rasterize_for_vlm(effective_kind, payload)
            if err_bl is None and png_bl is not None:
                stage = "structured_ocr_business_license"
                hit, cached = get_cached(stage, payload)
                if hit:
                    aliyun = cached
                else:
                    aliyun = ocr.extract_business_license(png_bl)
                    set_cached(stage, payload, aliyun)

                if aliyun:
                    w = list(kind_warnings)
                    w.append("primary_extractor:aliyun_ocr")
                    return {
                        "file_id": file_id,
                        "document_type": "business_license",
                        "structured": aliyun,
                        "warnings": w if w else [],
                    }
                fallback_warnings.append("aliyun_ocr_empty_fallback_vlm")
            else:
                fallback_warnings.append("aliyun_ocr_rasterize_failed_fallback_vlm")
        elif ocr is None:
            fallback_warnings.append("aliyun_ocr_unavailable_fallback_vlm")

        out = extract_business_license(kind=effective_kind, payload=payload, vlm=vlm)
        if _is_error_envelope(out):
            return _failed_record(
                file_id,
                out,
                extra_warnings=[*kind_warnings, *fallback_warnings],
            )

        rec = {
            "file_id": file_id,
            "document_type": "business_license",
            "structured": out,
        }
        warnings = [*kind_warnings, *fallback_warnings]
        if fallback_warnings:
            warnings.append("primary_extractor:vlm_fallback")
        if warnings:
            rec["warnings"] = warnings
        return rec

    if target_type == "financial_statement" and effective_kind == "xlsx":
        parsed = parse_financial_statement_xlsx(
            payload,
            source_hint=route.source_hint,
            vlm=vlm,
        )
        if isinstance(parsed, dict) and _is_error_envelope(parsed):
            return _failed_record(
                file_id,
                parsed,
                extra_warnings=kind_warnings,
                preserve_document_type="financial_statement",
            )
        assert isinstance(parsed, FinancialStatementXlsxParse)
        w = list(kind_warnings)
        w.append("primary_extractor:xlsx_structured")
        w.extend(parsed.warnings)
        rec = {
            "file_id": file_id,
            "document_type": "financial_statement",
            "structured": parsed.structured,
        }
        if w:
            rec["warnings"] = w
        return rec

    if target_type in ("id_card", "property_rights"):
        ocr = get_cloud_ocr_client()
        if ocr is not None and effective_kind in ("image", "pdf_page"):
            png_ocr, err_ocr = rasterize_for_vlm(effective_kind, payload)
            if err_ocr is None and png_ocr is not None:
                stage = f"structured_ocr:{target_type}"
                hit, cached = get_cached(stage, payload)
                if hit:
                    structured = cached
                else:
                    structured = (
                        ocr.extract_id_card(png_ocr)
                        if target_type == "id_card"
                        else ocr.extract_property_rights(png_ocr)
                    )
                    set_cached(stage, payload, structured)

                if structured:
                    w = list(kind_warnings)
                    w.append("primary_extractor:aliyun_ocr")
                    return {
                        "file_id": file_id,
                        "document_type": target_type,
                        "structured": structured,
                        "warnings": w if w else [],
                    }

    if target_type in ("unknown", "other"):
        rec = {
            "file_id": file_id,
            "document_type": target_type,
            "structured": _stub_structured(
                target_type, extraction_confidence=route.route_confidence
            ),
        }
        if kind_warnings:
            rec["warnings"] = kind_warnings
        return rec

    # 其余登记类型：OpenAiVisionExtractor 可走多文档 VLM；否则占位
    extract_fn = getattr(vlm, "extract_document_structured", None)
    if callable(extract_fn) and not isinstance(vlm, StubVlmExtractor):
        if effective_kind not in ("image", "pdf_page"):
            rec = {
                "file_id": file_id,
                "document_type": target_type,
                "structured": _stub_structured(
                    target_type,
                    extraction_confidence=route.route_confidence,
                )
                | {
                    "message": (
                        f"当前 kind={effective_kind!r} 无法走视觉模型；"
                        "请改为图片或 PDF，或安装 specaudit[vlm] 以栅格化 PDF 首页。"
                    ),
                },
            }
            if kind_warnings:
                rec["warnings"] = kind_warnings
            return rec

        png, err = rasterize_for_vlm(effective_kind, payload)
        if err is not None:
            return _failed_record(
                file_id,
                err,
                extra_warnings=kind_warnings,
                preserve_document_type=target_type,
            )
        assert png is not None
        mm_image, mm_mime, mm_warnings = prepare_image_for_multimodal(png)
        kind_warnings.extend(mm_warnings)
        try:
            structured = extract_fn(target_type, mm_image, mime=mm_mime)
        except VlmTimeoutError as exc:
            return _failed_record(
                file_id,
                build_error_envelope(
                    "ETL_VLM_TIMEOUT",
                    "VLM 超时或限流",
                    {"retryable": True, "detail": str(exc)},
                ),
                extra_warnings=kind_warnings,
                preserve_document_type=target_type,
            )
        except VlmRefusedError as exc:
            return _failed_record(
                file_id,
                build_error_envelope(
                    "ETL_EXTRACT_FAILED",
                    "多文档 VLM 拒绝或解析失败",
                    {"detail": str(exc)},
                ),
                extra_warnings=kind_warnings,
                preserve_document_type=target_type,
            )
        except Exception as exc:  # noqa: BLE001
            return _failed_record(
                file_id,
                build_error_envelope(
                    "ETL_EXTRACT_FAILED",
                    "多文档抽取未分类错误",
                    {"exception_type": type(exc).__name__},
                ),
                extra_warnings=kind_warnings,
                preserve_document_type=target_type,
            )

        rec = {
            "file_id": file_id,
            "document_type": target_type,
            "structured": structured,
        }
        if kind_warnings:
            rec["warnings"] = kind_warnings
        return rec

    # 无视觉模型时直接占位
    rec = {
        "file_id": file_id,
        "document_type": target_type,
        "structured": _stub_structured(
            target_type, extraction_confidence=route.route_confidence
        ),
    }
    if kind_warnings:
        rec["warnings"] = kind_warnings
    return rec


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
        可选 VLM 客户端；默认 ``get_vlm_extractor()``。
        未启用 ``SPECAUDIT_VLM_ENABLED`` 时为 Stub；
        启用且配置 API Key 时走 OpenAI 兼容 Vision，
        非执照类型会调用 ``extract_document_structured``。
    """
    client = vlm if vlm is not None else get_vlm_extractor()
    submission_id = submission["submission_id"]
    files: list[dict[str, Any]] = submission["files"]
    extractions: list[dict[str, Any]] = []

    for file_entry in files:
        extractions.append(
            _extract_one_file(file_entry, resolve_payload=resolve_payload, vlm=client)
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

    route = _route_one_file(
        file_entry=file_entry,
        file_id=file_id,
        payload=payload,
        effective_kind=effective_kind,
        normalized_hint=normalized,
        kind_warnings=list(kind_warnings),
    )
    return _extract_by_route(route, payload=payload, vlm=vlm)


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
    preserve_document_type: str | None = None,
) -> dict[str, Any]:
    rec: dict[str, Any] = {
        "file_id": file_id,
        "document_type": preserve_document_type or "unknown",
        "structured": {"etl_error": error},
    }
    w = list(extra_warnings or [])
    if w:
        rec["warnings"] = w
    return rec
