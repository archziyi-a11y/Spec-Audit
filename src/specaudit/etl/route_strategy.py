"""
Route 层策略表（可读 JSON 占位）。

说明
----
本仓库内以 POV 方式运行 ETL；策略表用于：
1) 定义 Route 步骤的调用顺序（占位）
2) 定义阈值与回退策略（占位，可由环境变量覆盖）

当前 Feature Unit 先交付“策略骨架 + 可追溯行为”，不强依赖全量策略求值。
"""

from __future__ import annotations

import json
import os
from typing import Any

_DEFAULT_STRATEGY: dict[str, Any] = {
    "version": "F-ETL-003-route-strategy-0.1",
    "route_order": [
        "path_hint",
        "generic_ocr_hint_optional",
        "visual_classifier_hint_optional",
        "no_hint_fallback",
    ],
    "no_hint_fallback": {
        # 与《补全计划书》§3.1 对齐：弱化无 hint 默认 business_license
        "document_type": "unknown",
        "route_confidence": 0.1,
    },
    "generic_ocr_hint_optional": {
        "provider": "aliyun",
        # 若未配置/未启用，Route 层会跳过该步骤（并保留可观测 warnings）
        "enabled_when_env": "SPECAUDIT_ALIYUN_OCR_ENABLED=true",
        "confidence_matched": 0.4,
        "confidence_not_matched": 0.0,
    },
    "visual_classifier_hint_optional": {
        "confidence_high": 0.7,
        "confidence_low": 0.2,
    },
}

_CACHED: dict[str, Any] | None = None


def get_route_strategy() -> dict[str, Any]:
    """
    返回可变策略配置（缓存）。

    可选覆盖：
    - `SPECAUDIT_ROUTE_STRATEGY_PATH`：指向 JSON 文件路径
    """

    global _CACHED
    if _CACHED is not None:
        return _CACHED

    path = os.environ.get("SPECAUDIT_ROUTE_STRATEGY_PATH")
    if path:
        try:
            with open(path, "r", encoding="utf-8") as f:
                _CACHED = json.load(f)
                return _CACHED
        except Exception:
            # 配置覆盖失败时回退默认策略（POV：避免阻断主路径）
            pass

    _CACHED = _DEFAULT_STRATEGY
    return _CACHED

