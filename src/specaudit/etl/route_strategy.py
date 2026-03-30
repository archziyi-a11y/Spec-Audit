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
    "budgets": {
        "max_classifier_calls_per_submission": None,
        "max_vlm_calls_per_submission": None,
    },
    # F-ETL-011：可配置候选（路径/文件名/邻目录 hint）；勿写死单客户包名
    "route_candidate_rules": {
        "enabled": True,
        "max_path_chars": 8192,
        "max_types_in_allowlist": 12,
        "min_score_threshold": 0.0,
        "sibling_hint_weight": 0.35,
        "max_sibling_scan": 64,
        "path_segment_rules": [
            {
                "contains": "business_license",
                "document_type": "business_license",
                "weight": 1.0,
            },
            {
                "contains": "营业执照",
                "document_type": "business_license",
                "weight": 1.1,
            },
            {
                "contains": "yyzz",
                "document_type": "business_license",
                "weight": 1.05,
            },
            {
                "contains": "biz_license",
                "document_type": "business_license",
                "weight": 1.0,
            },
            {
                "contains": "工商",
                "document_type": "business_license",
                "weight": 1.0,
            },
            {
                "contains": "主体资质",
                "document_type": "business_license",
                "weight": 1.1,
            },
            {"contains": "id_card", "document_type": "id_card", "weight": 1.0},
            {"contains": "idcard", "document_type": "id_card", "weight": 1.0},
            {
                "contains": "身份证",
                "document_type": "id_card",
                "weight": 1.05,
            },
            {
                "contains": "lease",
                "document_type": "lease_contract",
                "weight": 1.0,
            },
            {
                "contains": "租赁",
                "document_type": "lease_contract",
                "weight": 1.05,
            },
            {
                "contains": "property",
                "document_type": "property_rights",
                "weight": 1.0,
            },
            {
                "contains": "产权",
                "document_type": "property_rights",
                "weight": 1.05,
            },
            {
                "contains": "financial",
                "document_type": "financial_statement",
                "weight": 1.0,
            },
            {
                "contains": "财务报表",
                "document_type": "financial_statement",
                "weight": 1.1,
            },
            {
                "contains": "tax_return",
                "document_type": "tax_return",
                "weight": 1.0,
            },
            {
                "contains": "纳税申报",
                "document_type": "tax_return",
                "weight": 1.05,
            },
            {
                "contains": "tax_payment",
                "document_type": "tax_payment_certificate",
                "weight": 1.0,
            },
            {
                "contains": "完税",
                "document_type": "tax_payment_certificate",
                "weight": 1.05,
            },
            {
                "contains": "invoicing",
                "document_type": "tax_invoicing_limit_screenshot",
                "weight": 1.0,
            },
            {
                "contains": "开票额度",
                "document_type": "tax_invoicing_limit_screenshot",
                "weight": 1.05,
            },
            {
                "contains": "transaction",
                "document_type": "transaction_chain_document",
                "weight": 1.0,
            },
            {
                "contains": "交易",
                "document_type": "transaction_chain_document",
                "weight": 1.05,
            },
            {
                "contains": "subaccount",
                "document_type": "system_subaccount_evidence",
                "weight": 1.0,
            },
            {
                "contains": "子账号",
                "document_type": "system_subaccount_evidence",
                "weight": 1.05,
            },
        ],
        "filename_rules": [
            {
                "contains": "营业执照",
                "document_type": "business_license",
                "weight": 1.2,
            },
            {
                "contains": "yyzz",
                "document_type": "business_license",
                "weight": 1.18,
            },
            {
                "contains": "主体资质",
                "document_type": "business_license",
                "weight": 1.18,
            },
            {
                "contains": "身份证",
                "document_type": "id_card",
                "weight": 1.15,
            },
            {
                "contains": "租赁合同",
                "document_type": "lease_contract",
                "weight": 1.2,
            },
            {
                "contains": "产权",
                "document_type": "property_rights",
                "weight": 1.15,
            },
        ],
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

