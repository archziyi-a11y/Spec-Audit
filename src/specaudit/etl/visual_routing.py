"""视觉路由：轻量分类器与路径 hint 的合并策略（混合架构第一步）。"""

from __future__ import annotations

import os

from specaudit.etl.catalog import DOCUMENT_TYPE_IDS
from specaudit.etl.submission_budget import (
    SubmissionCallBudget,
    format_model_meta_warning,
)


def _truthy(name: str) -> bool:
    return os.environ.get(name, "").strip().lower() in ("1", "true", "yes", "on")


def merge_target_type_with_visual_route(
    normalized: str | None,
    effective_kind: str,
    payload: bytes,
    *,
    classifier_mode: str | None = None,
    min_confidence: float | None = None,
    budget: SubmissionCallBudget | None = None,
    allowed_document_types: frozenset[str] | None = None,
    route_candidate_warnings: list[str] | None = None,
) -> tuple[str | None, list[str]]:
    """
    在 ``SPECAUDIT_VISUAL_ROUTING_ENABLED`` 与 ``SPECAUDIT_CLASSIFIER_ENABLED``
    同时开启且分类器非 Stub 时，对栅格化图像做一次 **仅类型标签** 的预测，
    并与 zip 路径给出的 ``document_type_hint`` 按模式合并。

    ``classifier_mode`` / ``min_confidence`` 来自 ``optional_context`` 时
    **优先于** 环境变量（见 ``decisions_log`` D-ETL-010-M2）。

    Returns
    -------
    (target_hint, warnings)
        合并后的 ``document_type``（等价于原 ``normalized`` 语义），以及告警列表。
    """
    cand_ws = list(route_candidate_warnings or [])
    allow = (
        allowed_document_types
        if allowed_document_types is not None
        else DOCUMENT_TYPE_IDS
    )

    if not _truthy("SPECAUDIT_VISUAL_ROUTING_ENABLED"):
        return normalized, cand_ws
    if not _truthy("SPECAUDIT_CLASSIFIER_ENABLED"):
        return normalized, cand_ws
    if effective_kind not in ("image", "pdf_page"):
        return normalized, cand_ws

    from specaudit.etl.classifier import StubDocumentClassifier
    from specaudit.etl.classifier_factory import get_document_classifier

    classifier = get_document_classifier()
    if isinstance(classifier, StubDocumentClassifier):
        return normalized, cand_ws

    if budget is not None and not budget.try_begin_classifier_call():
        return normalized, cand_ws + ["route_budget_exhausted:classifier"]

    from specaudit.etl.classifier_openai import OpenAiDocumentClassifier
    from specaudit.etl.media import prepare_image_for_multimodal, rasterize_for_vlm

    png, err = rasterize_for_vlm(effective_kind, payload)
    if err is not None:
        msg = err.get("message", "") if isinstance(err, dict) else str(err)
        return normalized, cand_ws + [f"visual_routing_skipped: {msg}"]

    assert png is not None
    mm_image, mm_mime, mm_warnings = prepare_image_for_multimodal(png)
    cls_out: list[str] = []
    try:
        pred, conf = classifier.classify(
            mm_image,
            mime=mm_mime,
            allowed_document_types=allow,
            out_warnings=cls_out,
        )
    except TypeError:
        try:
            pred, conf = classifier.classify(mm_image, mime=mm_mime)
        except Exception as exc:  # noqa: BLE001
            return normalized, cand_ws + [
                f"visual_routing_classifier_failed: {type(exc).__name__}: {exc}"
            ]
        if pred not in allow:
            cls_out.append("visual_route_pred_not_in_allowlist_legacy_classifier")
            pred = "unknown"
    except Exception as exc:  # noqa: BLE001
        return normalized, cand_ws + [
            f"visual_routing_classifier_failed: {type(exc).__name__}: {exc}"
        ]
    warnings = list(mm_warnings) + cls_out + cand_ws

    if pred not in DOCUMENT_TYPE_IDS:
        pred = "unknown"
    elif pred not in allow:
        pred = "unknown"
        warnings.append("visual_route_pred_not_in_allowlist")

    if isinstance(classifier, OpenAiDocumentClassifier):
        warnings.append(format_model_meta_warning("classifier", classifier.model_id))

    if min_confidence is not None:
        min_conf = float(min_confidence)
    else:
        min_conf = float(os.environ.get("SPECAUDIT_CLASSIFIER_MIN_CONFIDENCE", "0.5"))

    if classifier_mode is not None and classifier_mode.strip():
        m = classifier_mode.strip().lower()
        mode = (
            m
            if m in ("fill_missing", "override")
            else os.environ.get("SPECAUDIT_CLASSIFIER_MODE", "fill_missing")
            .strip()
            .lower()
        )
    else:
        mode = (
            os.environ.get("SPECAUDIT_CLASSIFIER_MODE", "fill_missing")
            .strip()
            .lower()
        )

    if mode == "override":
        if pred != "unknown" and conf >= min_conf:
            w = list(warnings)
            if normalized and normalized != pred:
                w.append(
                    "visual_route_override: "
                    f"path_hint={normalized} -> visual={pred} (conf={conf:.2f})"
                )
            return pred, w
        return normalized, warnings

    # fill_missing：仅当路径未给出类型时采用视觉结果（仍保留候选/模型可观测 warnings）
    if normalized:
        return normalized, warnings
    if pred != "unknown" and conf >= min_conf:
        return pred, warnings + [f"visual_route_fill_missing: {pred} (conf={conf:.2f})"]
    # 弱化：无 hint / 视觉低置信时不再默认 business_license
    return "unknown", warnings + ["visual_route_fallback_unknown"]
