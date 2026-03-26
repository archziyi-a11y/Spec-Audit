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
from specaudit.etl.vlm import StubVlmExtractor, VlmExtractor, VlmRefusedError


def _tiny_png() -> bytes:
    buf = io.BytesIO()
    Image.new("RGB", (2, 2), color=(240, 240, 240)).save(buf, format="PNG")
    return buf.getvalue()


def _submission(files: list[dict[str, Any]]) -> dict[str, Any]:
    return {"submission_id": str(uuid.uuid4()), "files": files}


def _resolver(mapping: dict[str, bytes]):
    def _resolve(file_entry: dict[str, Any]) -> bytes | None:
        return mapping.get(file_entry["file_id"])

    return _resolve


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
    assert ex["document_type"] == "business_license"
    validate_business_license(ex["structured"])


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
