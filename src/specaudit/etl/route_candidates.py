"""
F-ETL-011：Route 层多候选（可配置规则）+ 分类器窄域 allowlist。

候选来源：``payload_ref`` 路径/文件名片段、同目录邻文件的 ``document_type_hint``。
规则表来自 ``route_strategy.json`` 的 ``route_candidate_rules``（勿硬编码单客户包名）。
"""

from __future__ import annotations

import posixpath
from typing import Any

from specaudit.etl.catalog import DOCUMENT_TYPE_IDS


def _rule_list(rules: dict[str, Any], key: str) -> list[dict[str, Any]]:
    raw = rules.get(key)
    if not isinstance(raw, list):
        return []
    out: list[dict[str, Any]] = []
    for item in raw:
        if isinstance(item, dict):
            out.append(item)
    return out


def _apply_keyword_rules(
    text: str,
    rule_items: list[dict[str, Any]],
    scores: dict[str, float],
) -> None:
    t = text
    for item in rule_items:
        needle = item.get("contains")
        if not isinstance(needle, str) or not needle.strip():
            continue
        if needle not in t:
            continue
        dt = item.get("document_type")
        if not isinstance(dt, str) or dt.strip() not in DOCUMENT_TYPE_IDS:
            continue
        try:
            w = float(item.get("weight", 1.0))
        except (TypeError, ValueError):
            w = 1.0
        if w <= 0:
            continue
        doc = dt.strip()
        scores[doc] = scores.get(doc, 0.0) + w


def score_route_candidates(
    *,
    payload_ref: str | None,
    sibling_entries: list[dict[str, Any]],
    rules: dict[str, Any],
) -> tuple[dict[str, float], list[str]]:
    """
    返回 (document_type -> 累计权重, warnings)。
    超长/非字符串 ``payload_ref`` 不抛异常，仅告警并跳过路径规则。
    """
    warnings: list[str] = []
    scores: dict[str, float] = {}

    max_len_raw = rules.get("max_path_chars", 8192)
    try:
        max_len = int(max_len_raw)
    except (TypeError, ValueError):
        max_len = 8192
    max_len = max(256, min(max_len, 1_048_576))

    path_ok: str | None = None
    if payload_ref is None:
        warnings.append("route_candidate_no_payload_ref")
    elif not isinstance(payload_ref, str):
        warnings.append("route_candidate_invalid_payload_ref_type")
    elif len(payload_ref) > max_len:
        warnings.append(f"route_candidate_path_too_long:{len(payload_ref)}")
    else:
        path_ok = posixpath.normpath(payload_ref.replace("\\", "/"))

    if path_ok is not None:
        _apply_keyword_rules(
            path_ok.lower(),
            _rule_list(rules, "path_segment_rules"),
            scores,
        )
        basename = path_ok.rsplit("/", 1)[-1] if path_ok else ""
        _apply_keyword_rules(
            basename.lower(),
            _rule_list(rules, "filename_rules"),
            scores,
        )

    try:
        s_weight = float(rules.get("sibling_hint_weight", 0.35))
    except (TypeError, ValueError):
        s_weight = 0.35
    try:
        max_sib = int(rules.get("max_sibling_scan", 64))
    except (TypeError, ValueError):
        max_sib = 64
    max_sib = max(0, min(max_sib, 500))

    for fe in sibling_entries[:max_sib]:
        hint = fe.get("document_type_hint")
        if not isinstance(hint, str):
            continue
        h = hint.strip()
        if h not in DOCUMENT_TYPE_IDS:
            continue
        scores[h] = scores.get(h, 0.0) + s_weight

    return scores, warnings


def build_classifier_allowlist(
    *,
    normalized_path_hint: str | None,
    payload_ref: str | None,
    sibling_entries: list[dict[str, Any]],
    strategy: dict[str, Any],
) -> tuple[frozenset[str], list[str]]:
    """
    视觉分类器调用前构造 ``document_type`` 窄域集合（总含 ``unknown``）。

    - 未配置或 ``enabled: false``：退回全目录 ``DOCUMENT_TYPE_IDS``。
    - 无路径分、无邻文件 hint、且无 zip 路径 hint：全目录。
    - 否则：路径 hint（若有）∪ 高分候选 Top-K ∪ ``unknown``。
    """
    raw_rules = strategy.get("route_candidate_rules")
    if not isinstance(raw_rules, dict):
        return frozenset(DOCUMENT_TYPE_IDS), []

    if raw_rules.get("enabled") is False:
        return frozenset(DOCUMENT_TYPE_IDS), ["route_candidate_rules_disabled"]

    scores, warnings = score_route_candidates(
        payload_ref=payload_ref,
        sibling_entries=sibling_entries,
        rules=raw_rules,
    )

    try:
        max_types = int(raw_rules.get("max_types_in_allowlist", 12))
    except (TypeError, ValueError):
        max_types = 12
    max_types = max(2, min(max_types, 32))

    try:
        min_score = float(raw_rules.get("min_score_threshold", 0.0))
    except (TypeError, ValueError):
        min_score = 0.0

    sorted_types = sorted(scores.items(), key=lambda x: (-x[1], x[0]))
    picked = [t for t, s in sorted_types if s >= min_score][:max_types]

    allow: set[str] = set(picked)
    allow.add("unknown")
    if normalized_path_hint:
        allow.add(normalized_path_hint)

    # 无可观测候选且路径未给 hint：不强行收窄
    if normalized_path_hint is None and not picked:
        return frozenset(DOCUMENT_TYPE_IDS), warnings

    if allow == {"unknown"} or not allow.difference({"unknown"}):
        return frozenset(DOCUMENT_TYPE_IDS), warnings + [
            "route_candidate_allowlist_fallback_full_catalog"
        ]

    summary = ",".join(sorted(allow - {"unknown"})[:8])
    if summary:
        warnings.append(f"route_candidate_allowlist:{summary}")

    return frozenset(allow), warnings


def sibling_entries_for_payload(
    all_files: list[dict[str, Any]] | None,
    payload_ref: str | None,
) -> list[dict[str, Any]]:
    """同目录（posix dirname）下的其它 file 条目，用于邻文件共现信号。"""
    if not all_files or payload_ref is None or not isinstance(payload_ref, str):
        return []
    cur = posixpath.normpath(payload_ref.replace("\\", "/"))
    parent = posixpath.dirname(cur)
    out: list[dict[str, Any]] = []
    for fe in all_files:
        pr = fe.get("payload_ref")
        if not isinstance(pr, str):
            continue
        n = posixpath.normpath(pr.replace("\\", "/"))
        if n == cur:
            continue
        if posixpath.dirname(n) == parent:
            out.append(fe)
    return out
