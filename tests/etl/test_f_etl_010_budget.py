"""F-ETL-010 M2：包级分类 / VLM 调用预算。"""

from __future__ import annotations

import uuid
from typing import Any

import pytest

from specaudit.etl import extract_qualification_bundle
from specaudit.etl.vlm import StubVlmExtractor


def _tiny_png() -> bytes:
    import io

    from PIL import Image

    buf = io.BytesIO()
    Image.new("RGB", (2, 2), color=(200, 200, 200)).save(buf, format="PNG")
    return buf.getvalue()


def _submission(files: list[dict[str, Any]]) -> dict[str, Any]:
    return {"submission_id": str(uuid.uuid4()), "files": files}


def _resolver(mapping: dict[str, bytes]):
    def _resolve(file_entry: dict[str, Any]) -> bytes | None:
        return mapping.get(file_entry["file_id"])

    return _resolve


@pytest.fixture
def route_strategy_budget(monkeypatch: Any) -> Any:
    import specaudit.etl.classifier_factory as cf
    import specaudit.etl.route_strategy as rs

    prev = rs._CACHED
    cf._cached = None
    strat = {**rs._DEFAULT_STRATEGY}
    rs._CACHED = strat
    yield strat
    rs._CACHED = prev
    cf._cached = None


def test_classifier_budget_exhausted_on_second_file(
    monkeypatch: Any, route_strategy_budget: dict[str, Any]
) -> None:
    route_strategy_budget["budgets"] = {
        "max_classifier_calls_per_submission": 1,
        "max_vlm_calls_per_submission": None,
    }
    monkeypatch.setenv("SPECAUDIT_VISUAL_ROUTING_ENABLED", "1")
    monkeypatch.setenv("SPECAUDIT_CLASSIFIER_ENABLED", "1")

    class _CountingClassifier:
        n = 0

        def classify(
            self,
            image_png: bytes,
            mime: str = "image/png",
            allowed_document_types: frozenset[str] | None = None,
            out_warnings: list[str] | None = None,
        ) -> tuple[str, float]:  # noqa: ARG002
            _ = allowed_document_types, out_warnings
            _CountingClassifier.n += 1
            return "id_card", 0.95

    import specaudit.etl.bundle as bundle_mod

    monkeypatch.setattr(
        "specaudit.etl.classifier_factory.get_document_classifier",
        lambda: _CountingClassifier(),
    )
    monkeypatch.setattr(bundle_mod, "get_general_ocr_client", lambda: None)
    monkeypatch.setattr(bundle_mod, "get_cloud_ocr_client", lambda: None)

    png = _tiny_png()
    sub = _submission(
        [
            {
                "file_id": "a",
                "kind": "image",
                "payload_ref": "x",
            },
            {
                "file_id": "b",
                "kind": "image",
                "payload_ref": "y",
            },
        ]
    )
    bundle = extract_qualification_bundle(
        sub,
        resolve_payload=_resolver({"a": png, "b": png}),
    )
    assert _CountingClassifier.n == 1
    w1 = bundle["extractions"][1].get("warnings", [])
    assert any("route_budget_exhausted:classifier" in x for x in w1)


def test_vlm_budget_exhausted_on_second_file(
    monkeypatch: Any, route_strategy_budget: dict[str, Any]
) -> None:
    route_strategy_budget["budgets"] = {
        "max_classifier_calls_per_submission": None,
        "max_vlm_calls_per_submission": 1,
    }
    monkeypatch.setenv("SPECAUDIT_VISUAL_ROUTING_ENABLED", "0")

    class _MiniVlm:
        calls = 0

        def extract_license_fields(
            self,
            image_bytes: bytes,
            *,
            mime: str | None,
        ) -> dict:  # noqa: ARG002
            return StubVlmExtractor().extract_license_fields(image_bytes, mime=mime)

        def extract_document_structured(
            self,
            document_type: str,
            image_bytes: bytes,
            *,
            mime: str | None,
        ) -> dict[str, Any]:
            _MiniVlm.calls += 1
            return {
                "document_type": document_type,
                "extraction_confidence": 0.82,
                "pov_note": "test",
            }

    import specaudit.etl.bundle as bundle_mod

    monkeypatch.setattr(bundle_mod, "get_general_ocr_client", lambda: None)
    monkeypatch.setattr(bundle_mod, "get_cloud_ocr_client", lambda: None)

    png = _tiny_png()
    sub = _submission(
        [
            {
                "file_id": "x1",
                "kind": "image",
                "payload_ref": "p1",
                "document_type_hint": "lease_contract",
            },
            {
                "file_id": "x2",
                "kind": "image",
                "payload_ref": "p2",
                "document_type_hint": "lease_contract",
            },
        ]
    )
    vlm = _MiniVlm()
    bundle = extract_qualification_bundle(
        sub,
        resolve_payload=_resolver({"x1": png, "x2": png}),
        vlm=vlm,
    )
    assert vlm.calls == 1
    w2 = bundle["extractions"][1].get("warnings", [])
    assert any("route_budget_exhausted:vlm" in x for x in w2)
    assert bundle["extractions"][1]["structured"].get("stub") is True
