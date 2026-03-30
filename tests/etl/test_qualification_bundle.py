"""F-ETL-002：材料包 qualification_submission → qualification_bundle。"""

from __future__ import annotations

import io
import uuid
from typing import Any

from PIL import Image

from specaudit.etl import (
    DOCUMENT_TYPE_IDS,
    extract_qualification_bundle,
    validate_business_license,
)
from specaudit.etl.ocr_cache import reset_ocr_cache
from specaudit.etl.visual_routing import merge_target_type_with_visual_route
from specaudit.etl.vlm import StubVlmExtractor, VlmExtractor, VlmRefusedError


def _tiny_png() -> bytes:
    buf = io.BytesIO()
    Image.new("RGB", (2, 2), color=(240, 240, 240)).save(buf, format="PNG")
    return buf.getvalue()


def _large_png() -> bytes:
    buf = io.BytesIO()
    im = Image.new("RGB", (1200, 900))
    # 生成低可压缩图，确保能触发多模态压缩分支
    pixels = [
        ((i * 37) % 256, (i * 73) % 256, (i * 19) % 256)
        for i in range(1200 * 900)
    ]
    im.putdata(pixels)
    im.save(buf, format="PNG")
    return buf.getvalue()


def _submission(files: list[dict[str, Any]]) -> dict[str, Any]:
    return {"submission_id": str(uuid.uuid4()), "files": files}


def _resolver(mapping: dict[str, bytes]):
    def _resolve(file_entry: dict[str, Any]) -> bytes | None:
        return mapping.get(file_entry["file_id"])

    return _resolve


def test_merge_visual_route_noop_without_env() -> None:
    """未开启 SPECAUDIT_VISUAL_ROUTING_ENABLED 时合并逻辑不改变路径 hint。"""
    png = _tiny_png()
    out = merge_target_type_with_visual_route("lease_contract", "image", png)
    assert out == ("lease_contract", [])


def test_document_type_catalog_matches_contract_list() -> None:
    """与 extraction_record 枚举同步（与 rule_catalog document_type_catalog 对齐）。"""
    expected = {
        "business_license",
        "id_card",
        "lease_contract",
        "property_rights",
        "financial_statement",
        "tax_return",
        "tax_payment_certificate",
        "tax_invoicing_limit_screenshot",
        "transaction_chain_document",
        "system_subaccount_evidence",
        "other",
        "unknown",
    }
    assert DOCUMENT_TYPE_IDS == expected


def test_multi_file_bundle_license_and_id_card_stub() -> None:
    png = _tiny_png()
    sub = _submission(
        [
            {
                "file_id": "a",
                "kind": "image",
                "payload_ref": "x",
                "document_type_hint": "business_license",
            },
            {
                "file_id": "b",
                "kind": "image",
                "payload_ref": "y",
                "document_type_hint": "id_card",
            },
        ]
    )
    bundle = extract_qualification_bundle(
        sub,
        resolve_payload=_resolver({"a": png, "b": png}),
    )
    assert bundle["submission_id"] == sub["submission_id"]
    assert len(bundle["extractions"]) == 2
    e0, e1 = bundle["extractions"]
    assert e0["document_type"] == "business_license"
    validate_business_license(e0["structured"])
    assert e1["document_type"] == "id_card"
    assert e1["structured"]["stub"] is True


def test_declared_kind_pdf_page_but_payload_is_png_magic() -> None:
    """魔数与声明 kind 不一致：以魔数为准并产生告警。"""
    png = _tiny_png()
    sub = _submission(
        [
            {
                "file_id": "m",
                "kind": "pdf_page",
                "payload_ref": "p",
                "document_type_hint": "business_license",
            },
        ]
    )
    bundle = extract_qualification_bundle(
        sub,
        resolve_payload=_resolver({"m": png}),
    )
    ex = bundle["extractions"][0]
    assert ex["document_type"] == "business_license"
    assert ex["warnings"]
    assert any("kind_mismatch" in w for w in ex["warnings"])
    validate_business_license(ex["structured"])


def test_one_file_extract_failure_others_succeed() -> None:
    png = _tiny_png()
    stub = StubVlmExtractor()

    class RefuseSecond(VlmExtractor):
        """仅第二次 VLM 调用失败，模拟单文件版式失败、同包其余文件成功。"""

        def __init__(self) -> None:
            self._calls = 0

        def extract_license_fields(
            self, image_bytes: bytes, *, mime: str | None
        ) -> dict[str, Any]:
            self._calls += 1
            if self._calls == 1:
                return stub.extract_license_fields(image_bytes, mime=mime)
            raise VlmRefusedError("bad")

    sub = _submission(
        [
            {
                "file_id": "ok",
                "kind": "image",
                "payload_ref": "1",
                "document_type_hint": "business_license",
            },
            {
                "file_id": "bad",
                "kind": "image",
                "payload_ref": "2",
                "document_type_hint": "business_license",
            },
        ]
    )
    bundle = extract_qualification_bundle(
        sub,
        resolve_payload=_resolver({"ok": png, "bad": png}),
        vlm=RefuseSecond(),
    )
    assert bundle["extractions"][0]["document_type"] == "business_license"
    validate_business_license(bundle["extractions"][0]["structured"])
    assert bundle["extractions"][1]["document_type"] == "unknown"
    err = bundle["extractions"][1]["structured"]["etl_error"]
    assert err["code"] == "ETL_EXTRACT_FAILED"


def test_invalid_document_type_hint_returns_unsupported_media() -> None:
    png = _tiny_png()
    sub = _submission(
        [
            {
                "file_id": "x",
                "kind": "image",
                "payload_ref": "r",
                "document_type_hint": "not_in_catalog",
            },
        ]
    )
    bundle = extract_qualification_bundle(
        sub,
        resolve_payload=_resolver({"x": png}),
    )
    ex = bundle["extractions"][0]
    assert ex["document_type"] == "unknown"
    err = ex["structured"]["etl_error"]
    assert err["code"] == "ETL_UNSUPPORTED_MEDIA"


def test_unresolved_payload_ref_returns_unreadable() -> None:
    sub = _submission(
        [
            {
                "file_id": "wd",
                "kind": "image",
                "payload_ref": "wedrive://unresolved",
                "document_type_hint": "business_license",
                "source_hint": ".WeDrive",
            },
        ]
    )
    bundle = extract_qualification_bundle(
        sub,
        resolve_payload=lambda _f: None,
    )
    ex = bundle["extractions"][0]
    assert ex["structured"]["etl_error"]["code"] == "ETL_PAYLOAD_UNREADABLE"


def test_no_hint_defaults_to_license_when_image() -> None:
    png = _tiny_png()
    sub = _submission(
        [
            {
                "file_id": "n",
                "kind": "image",
                "payload_ref": "r",
            },
        ]
    )
    bundle = extract_qualification_bundle(
        sub,
        resolve_payload=_resolver({"n": png}),
    )
    ex = bundle["extractions"][0]
    assert ex["document_type"] == "unknown"
    assert ex["structured"]["stub"] is True


def test_ocr_structured_is_cached_for_same_payload() -> None:
    png = _tiny_png()
    reset_ocr_cache()

    class FakeStructuredOcr:
        def __init__(self) -> None:
            self.calls = 0

        def extract_business_license(self, image_bytes: bytes) -> dict[str, Any] | None:
            self.calls += 1
            _ = image_bytes
            return {"document_type": "business_license", "extraction_confidence": 0.9}

        def extract_id_card(self, image_bytes: bytes) -> dict[str, Any] | None:  # noqa: ARG002
            return None

        def extract_property_rights(self, image_bytes: bytes) -> dict[str, Any] | None:  # noqa: ARG002
            return None

    fake = FakeStructuredOcr()

    # 仅对结构化 OCR 做替换：Route/visual classifier 在测试环境默认关闭
    import specaudit.etl.bundle as bundle_mod

    old = bundle_mod.get_cloud_ocr_client
    try:
        bundle_mod.get_cloud_ocr_client = lambda: fake  # type: ignore[assignment]

        sub = _submission(
            [
                {
                    "file_id": "a",
                    "kind": "image",
                    "payload_ref": "x",
                    "document_type_hint": "business_license",
                },
                {
                    "file_id": "b",
                    "kind": "image",
                    "payload_ref": "y",
                    "document_type_hint": "business_license",
                },
            ]
        )

        # a/b 使用相同 payload bytes，验证 structured OCR 只调用一次
        resolver = _resolver({"a": png, "b": png})
        bundle = extract_qualification_bundle(
            sub, resolve_payload=resolver, vlm=StubVlmExtractor()
        )
        assert bundle["submission_id"] == sub["submission_id"]
        assert bundle["extractions"][0]["document_type"] == "business_license"
        assert bundle["extractions"][1]["document_type"] == "business_license"
        assert fake.calls == 1
    finally:
        bundle_mod.get_cloud_ocr_client = old  # type: ignore[assignment]


def test_resolver_exception_maps_to_unreadable() -> None:
    sub = _submission(
        [
            {
                "file_id": "e",
                "kind": "image",
                "payload_ref": "r",
                "document_type_hint": "business_license",
            },
        ]
    )

    def boom(_f: dict[str, Any]) -> bytes | None:
        raise RuntimeError("simulated host failure")

    bundle = extract_qualification_bundle(sub, resolve_payload=boom)
    err = bundle["extractions"][0]["structured"]["etl_error"]
    assert err["code"] == "ETL_PAYLOAD_UNREADABLE"


def test_multimodal_policy_changes_vlm_input_mime(monkeypatch: Any) -> None:
    png = _large_png()

    class CaptureVlm:
        def __init__(self) -> None:
            self.mime: str | None = None

        def extract_license_fields(
            self, image_bytes: bytes, *, mime: str | None
        ) -> dict[str, Any]:
            _ = image_bytes
            self.mime = mime
            return {
                "document_type": "business_license",
                "unified_social_credit_code": "91110000MA0123456X",
                "legal_name": "POV 示例有限公司",
                "legal_representative": "示例法人",
                "establishment_date": "2020-01-15",
                "valid_until": "长期",
                "extraction_confidence": 0.92,
                "warnings": [],
            }

        def extract_document_structured(
            self,
            document_type: str,
            image_bytes: bytes,
            *,
            mime: str | None,
        ) -> dict[str, Any]:
            self.mime = mime
            return {
                "document_type": document_type,
                "extraction_confidence": 0.71,
                "size": len(image_bytes),
            }

    monkeypatch.setenv("SPECAUDIT_MM_IMAGE_POLICY_ENABLED", "1")
    monkeypatch.setenv("SPECAUDIT_MM_MAX_EDGE", "256")
    monkeypatch.setenv("SPECAUDIT_MM_MAX_BYTES", "12000")
    monkeypatch.setenv("SPECAUDIT_MM_JPEG_QUALITY_START", "80")
    monkeypatch.setenv("SPECAUDIT_MM_JPEG_QUALITY_MIN", "40")
    monkeypatch.setenv("SPECAUDIT_MM_JPEG_QUALITY_STEP", "10")

    vlm = CaptureVlm()
    sub = _submission(
        [
            {
                "file_id": "m",
                "kind": "image",
                "payload_ref": "r",
                "document_type_hint": "lease_contract",
            },
        ]
    )
    bundle = extract_qualification_bundle(
        sub,
        resolve_payload=_resolver({"m": png}),
        vlm=vlm,
    )
    ex = bundle["extractions"][0]
    assert ex["document_type"] == "lease_contract"
    assert vlm.mime in ("image/png", "image/jpeg")
    assert any(w.startswith("mm_") for w in ex.get("warnings", []))


def test_route_generic_ocr_keywords_fill_missing_hint(monkeypatch: Any) -> None:
    png = _tiny_png()
    reset_ocr_cache()

    class FakeGeneralOcr:
        def extract_general_text(self, image_bytes: bytes) -> str:  # noqa: ARG002
            return "统一社会信用代码 营业执照"

    import specaudit.etl.bundle as bundle_mod

    old_general = bundle_mod.get_general_ocr_client
    old_cloud = bundle_mod.get_cloud_ocr_client
    try:
        monkeypatch.setattr(
            bundle_mod, "get_general_ocr_client", lambda: FakeGeneralOcr()
        )
        # 关闭结构化 OCR，避免该测试依赖云端行为
        monkeypatch.setattr(bundle_mod, "get_cloud_ocr_client", lambda: None)
        sub = _submission([{"file_id": "g1", "kind": "image", "payload_ref": "r"}])
        bundle = extract_qualification_bundle(
            sub, resolve_payload=_resolver({"g1": png})
        )
    finally:
        bundle_mod.get_general_ocr_client = old_general  # type: ignore[assignment]
        bundle_mod.get_cloud_ocr_client = old_cloud  # type: ignore[assignment]

    ex = bundle["extractions"][0]
    assert ex["document_type"] == "business_license"
    assert any("route_hint:generic_ocr:business_license" in w for w in ex["warnings"])


def test_route_generic_ocr_no_match_keeps_unknown_fallback(monkeypatch: Any) -> None:
    png = _tiny_png()
    reset_ocr_cache()

    class FakeGeneralOcr:
        def extract_general_text(self, image_bytes: bytes) -> str:  # noqa: ARG002
            return "这是一个无关文本，不含证照类型关键词"

    import specaudit.etl.bundle as bundle_mod

    old_general = bundle_mod.get_general_ocr_client
    try:
        monkeypatch.setattr(
            bundle_mod, "get_general_ocr_client", lambda: FakeGeneralOcr()
        )
        sub = _submission([{"file_id": "g2", "kind": "image", "payload_ref": "r"}])
        bundle = extract_qualification_bundle(
            sub, resolve_payload=_resolver({"g2": png})
        )
    finally:
        bundle_mod.get_general_ocr_client = old_general  # type: ignore[assignment]

    ex = bundle["extractions"][0]
    assert ex["document_type"] == "unknown"
    assert ex["structured"]["stub"] is True
    assert any("generic_ocr_no_doc_hint_match" in w for w in ex.get("warnings", []))
    assert any("route_no_hint_fallback" in w for w in ex.get("warnings", []))


def test_visual_route_merges_when_no_path_hint(monkeypatch: Any) -> None:
    png = _tiny_png()
    reset_ocr_cache()

    class FakeGeneralOcr:
        def extract_general_text(self, image_bytes: bytes) -> str:  # noqa: ARG002
            return ""

    import specaudit.etl.bundle as bundle_mod

    old_general = bundle_mod.get_general_ocr_client
    old_merge = bundle_mod.merge_target_type_with_visual_route
    try:
        monkeypatch.setattr(
            bundle_mod, "get_general_ocr_client", lambda: FakeGeneralOcr()
        )
        monkeypatch.setattr(
            bundle_mod,
            "merge_target_type_with_visual_route",
            lambda normalized, effective_kind, payload, **kwargs: (
                "tax_return",
                ["visual_route_fill_missing: tax_return (conf=0.91)"],
            ),
        )
        sub = _submission([{"file_id": "v1", "kind": "image", "payload_ref": "r"}])
        bundle = extract_qualification_bundle(
            sub, resolve_payload=_resolver({"v1": png}), vlm=StubVlmExtractor()
        )
    finally:
        bundle_mod.get_general_ocr_client = old_general  # type: ignore[assignment]
        bundle_mod.merge_target_type_with_visual_route = old_merge  # type: ignore[assignment]

    ex = bundle["extractions"][0]
    assert ex["document_type"] == "tax_return"
    assert any(
        "visual_route_fill_missing: tax_return" in w for w in ex.get("warnings", [])
    )
