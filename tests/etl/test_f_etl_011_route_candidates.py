"""F-ETL-011：多候选规则、窄域 allowlist、恶意路径与 JSON 校验。"""

from __future__ import annotations

import pytest

from specaudit.etl.catalog import DOCUMENT_TYPE_IDS
from specaudit.etl.classifier_json import coerce_classifier_json
from specaudit.etl.route_candidates import (
    build_classifier_allowlist,
    score_route_candidates,
    sibling_entries_for_payload,
)


def test_score_candidates_normal_path() -> None:
    rules = {
        "path_segment_rules": [
            {
                "contains": "contracts/lease",
                "document_type": "lease_contract",
                "weight": 2.0,
            },
        ],
        "filename_rules": [
            {
                "contains": "report",
                "document_type": "financial_statement",
                "weight": 1.0,
            },
        ],
        "sibling_hint_weight": 0.5,
        "max_sibling_scan": 10,
    }
    sibs = [
        {"payload_ref": "same/dir/other.pdf", "document_type_hint": "id_card"},
    ]
    scores, w = score_route_candidates(
        payload_ref="same/dir/contracts/lease/report.pdf",
        sibling_entries=sibs,
        rules=rules,
    )
    assert scores.get("lease_contract", 0) >= 2.0
    assert scores.get("id_card", 0) >= 0.5
    assert scores.get("financial_statement", 0) >= 1.0
    assert not any("too_long" in x for x in w)


def test_malicious_long_path_no_crash() -> None:
    rules = {"max_path_chars": 100, "path_segment_rules": []}
    huge = "a/" * 2000 + "x.pdf"
    scores, w = score_route_candidates(
        payload_ref=huge,
        sibling_entries=[],
        rules=rules,
    )
    assert scores == {}
    assert any("route_candidate_path_too_long" in x for x in w)


def test_build_allowlist_fallback_when_no_signal() -> None:
    strategy = {
        "route_candidate_rules": {
            "enabled": True,
            "path_segment_rules": [
                {
                    "contains": "never_match_xyz",
                    "document_type": "other",
                    "weight": 1.0,
                },
            ],
        }
    }
    allow, _ = build_classifier_allowlist(
        normalized_path_hint=None,
        payload_ref="foo/bar.pdf",
        sibling_entries=[],
        strategy=strategy,
    )
    assert allow == frozenset(DOCUMENT_TYPE_IDS)


def test_build_allowlist_includes_path_hint_and_top_candidates() -> None:
    strategy = {
        "route_candidate_rules": {
            "enabled": True,
            "max_types_in_allowlist": 4,
            "path_segment_rules": [
                {
                    "contains": "tax_return",
                    "document_type": "tax_return",
                    "weight": 1.0,
                },
                {
                    "contains": "财务报表",
                    "document_type": "financial_statement",
                    "weight": 1.0,
                },
            ],
        }
    }
    allow, w = build_classifier_allowlist(
        normalized_path_hint="business_license",
        payload_ref="pkg/财务报表/2023.pdf",
        sibling_entries=[],
        strategy=strategy,
    )
    assert "unknown" in allow
    assert "business_license" in allow
    assert "financial_statement" in allow
    assert any("route_candidate_allowlist:" in x for x in w)


def test_sibling_entries_for_payload() -> None:
    files = [
        {"payload_ref": "a/b/doc1.pdf"},
        {"payload_ref": "a/b/doc2.pdf"},
        {"payload_ref": "a/c/other.pdf"},
    ]
    s = sibling_entries_for_payload(files, "a/b/doc1.pdf")
    assert len(s) == 1
    assert s[0]["payload_ref"] == "a/b/doc2.pdf"


def test_coerce_classifier_json_allowlist_reject() -> None:
    dt, conf, w = coerce_classifier_json(
        {"document_type": "business_license", "confidence": 0.9},
        allowed_document_types=frozenset({"id_card", "unknown"}),
    )
    assert dt == "unknown"
    assert conf == 0.0
    assert any("not_in_allowlist" in x for x in w)


def test_coerce_classifier_json_schema_reject() -> None:
    dt, conf, w = coerce_classifier_json(
        {"document_type": "id_card"},
        allowed_document_types=frozenset(DOCUMENT_TYPE_IDS),
    )
    assert dt == "unknown"
    assert conf == 0.0
    assert any("schema_reject" in x for x in w)


@pytest.fixture
def visual_classifier_on(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("SPECAUDIT_VISUAL_ROUTING_ENABLED", "1")
    monkeypatch.setenv("SPECAUDIT_CLASSIFIER_ENABLED", "1")


def _tiny_png() -> bytes:
    import io

    from PIL import Image

    buf = io.BytesIO()
    Image.new("RGB", (2, 2), color=(200, 200, 200)).save(buf, format="PNG")
    return buf.getvalue()


def test_legacy_classifier_outside_allowlist_dropped(
    monkeypatch: pytest.MonkeyPatch, visual_classifier_on: None
) -> None:
    from specaudit.etl.classifier import StubDocumentClassifier
    from specaudit.etl.visual_routing import merge_target_type_with_visual_route

    class _LegacyClassifier:
        def classify(
            self,
            image_png: bytes,
            *,
            mime: str = "image/png",
        ) -> tuple[str, float]:
            _ = image_png, mime
            return "business_license", 0.99

    inst = _LegacyClassifier()
    assert not isinstance(inst, StubDocumentClassifier)

    monkeypatch.setattr(
        "specaudit.etl.classifier_factory.get_document_classifier",
        lambda: inst,
    )

    png = _tiny_png()

    allow = frozenset({"id_card", "unknown"})
    merged, warnings = merge_target_type_with_visual_route(
        None,
        "image",
        png,
        allowed_document_types=allow,
        route_candidate_warnings=[],
    )
    assert merged == "unknown"
    assert any(
        "visual_route_pred_not_in_allowlist_legacy_classifier" in x
        or "visual_route_fallback_unknown" in x
        for x in warnings
    )
