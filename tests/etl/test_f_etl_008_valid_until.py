"""F-ETL-008：营业期限规范化、云 OCR 字段合并、路由候选（零外网）。"""

from __future__ import annotations

import json

from specaudit.etl.aliyun_ocr import (
    _coalesce_valid_period_from_inner,
    _parse_business_license_data,
)
from specaudit.etl.route_candidates import score_route_candidates
from specaudit.etl.validate_license import (
    extract_valid_until_for_license_rules,
    finalize_business_license_structured,
)


def test_extract_valid_until_long_term_phrases() -> None:
    assert extract_valid_until_for_license_rules("长期") == "长期"
    assert extract_valid_until_for_license_rules("  无固定期限  ") == "无固定期限"
    assert extract_valid_until_for_license_rules("2010-01-01至长期") == "长期"
    assert (
        extract_valid_until_for_license_rules("2010年01月01日至2040年01月01日")
        == "2040-01-01"
    )


def test_extract_valid_until_preserves_unparsed_tail() -> None:
    """无法解析为日期时保留原文，避免误删。"""
    raw = "见附件"
    assert extract_valid_until_for_license_rules(raw) == raw


def test_finalize_business_license_structured_in_place() -> None:
    d = {
        "document_type": "business_license",
        "extraction_confidence": 0.9,
        "valid_until": "2000-01-01至2099-12-31",
    }
    finalize_business_license_structured(d)
    assert d["valid_until"] == "2099-12-31"


def test_coalesce_valid_period_from_inner_valid_to_date() -> None:
    inner = {"creditCode": "91110000MA0123456X", "validToDate": "2035-06-30"}
    assert _coalesce_valid_period_from_inner(inner) == "2035-06-30"


def test_parse_business_license_data_valid_to_date_only() -> None:
    raw = json.dumps(
        {
            "data": {
                "creditCode": "91110000MA0123456X",
                "companyName": "测",
                "validToDate": "2040-01-15",
            }
        }
    )
    out = _parse_business_license_data(raw)
    assert out is not None
    assert out.get("valid_until") == "2040-01-15"


def test_route_candidate_yyzz_path_scores_business_license() -> None:
    rules = {
        "path_segment_rules": [
            {"contains": "yyzz", "document_type": "business_license", "weight": 1.05},
        ],
        "filename_rules": [],
        "sibling_hint_weight": 0.0,
        "max_sibling_scan": 0,
    }
    scores, _ = score_route_candidates(
        payload_ref="qual/味之轩/yyzz_scan.png",
        sibling_entries=[],
        rules=rules,
    )
    assert scores.get("business_license", 0) >= 1.05
