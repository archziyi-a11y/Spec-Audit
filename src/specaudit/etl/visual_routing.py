"""视觉路由：轻量分类器与路径 hint 的合并策略（混合架构第一步）。"""

from __future__ import annotations

import os

from specaudit.etl.catalog import DOCUMENT_TYPE_IDS


def _truthy(name: str) -> bool:
    return os.environ.get(name, "").strip().lower() in ("1", "true", "yes", "on")


def merge_target_type_with_visual_route(
    normalized: str | None,
    effective_kind: str,
    payload: bytes,
) -> tuple[str | None, list[str]]:
    """
    在 ``SPECAUDIT_VISUAL_ROUTING_ENABLED`` 与 ``SPECAUDIT_CLASSIFIER_ENABLED``
    同时开启且分类器非 Stub 时，对栅格化图像做一次 **仅类型标签** 的预测，
    并与 zip 路径给出的 ``document_type_hint`` 按模式合并。

    Returns
    -------
    (target_hint, warnings)
        合并后的 ``document_type``（等价于原 ``normalized`` 语义），以及告警列表。
    """
    if not _truthy("SPECAUDIT_VISUAL_ROUTING_ENABLED"):
        return normalized, []
    if not _truthy("SPECAUDIT_CLASSIFIER_ENABLED"):
        return normalized, []
    if effective_kind not in ("image", "pdf_page"):
        return normalized, []

    from specaudit.etl.classifier import StubDocumentClassifier
    from specaudit.etl.classifier_factory import get_document_classifier

    classifier = get_document_classifier()
    if isinstance(classifier, StubDocumentClassifier):
        return normalized, []

    from specaudit.etl.media import prepare_image_for_multimodal, rasterize_for_vlm

    png, err = rasterize_for_vlm(effective_kind, payload)
    if err is not None:
        msg = err.get("message", "") if isinstance(err, dict) else str(err)
        return normalized, [f"visual_routing_skipped: {msg}"]

    assert png is not None
    mm_image, mm_mime, mm_warnings = prepare_image_for_multimodal(png)
    try:
        pred, conf = classifier.classify(mm_image, mime=mm_mime)
    except Exception as exc:  # noqa: BLE001
        return normalized, [
            f"visual_routing_classifier_failed: {type(exc).__name__}: {exc}"
        ]
    warnings = list(mm_warnings)

    if pred not in DOCUMENT_TYPE_IDS:
        pred = "unknown"

    min_conf = float(os.environ.get("SPECAUDIT_CLASSIFIER_MIN_CONFIDENCE", "0.5"))
    mode = os.environ.get("SPECAUDIT_CLASSIFIER_MODE", "fill_missing").strip().lower()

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

    # fill_missing：仅当路径未给出类型时采用视觉结果
    if normalized:
        return normalized, []
    if pred != "unknown" and conf >= min_conf:
        return pred, warnings + [f"visual_route_fill_missing: {pred} (conf={conf:.2f})"]
    # 弱化：无 hint / 视觉低置信时不再默认 business_license
    return "unknown", warnings + ["visual_route_fallback_unknown"]
