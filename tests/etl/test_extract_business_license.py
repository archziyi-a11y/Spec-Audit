"""F-ETL-001：营业执照抽取与错误信封（契约对齐 D-POV-007，无破坏性契约变更）。"""

from __future__ import annotations

import io
from pathlib import Path
from typing import Any

from PIL import Image

from specaudit.etl import (
    StubVlmExtractor,
    extract_business_license,
    validate_business_license,
)
from specaudit.etl.vlm import VlmExtractor, VlmRefusedError, VlmTimeoutError

_REPO_ROOT = Path(__file__).resolve().parents[2]
_BUSINESS_LICENSE_SCHEMA = (
    _REPO_ROOT / "workspace" / "contract_docs" / "business_license_schema.json"
)


def _tiny_png() -> bytes:
    buf = io.BytesIO()
    Image.new("RGB", (2, 2), color=(240, 240, 240)).save(buf, format="PNG")
    return buf.getvalue()


def test_schema_file_exists_for_contract_sync() -> None:
    assert _BUSINESS_LICENSE_SCHEMA.is_file(), "contract_docs 真源须在仓库内可解析"


def test_extract_with_stub_vlm_returns_valid_license() -> None:
    out = extract_business_license(kind="image", payload=_tiny_png())
    assert "code" not in out
    validate_business_license(out)
    assert out["document_type"] == "business_license"
    assert out["unified_social_credit_code"] == "91110000MA0123456X"


def test_empty_payload_returns_unreadable() -> None:
    out = extract_business_license(kind="image", payload=b"")
    assert out == {
        "code": "ETL_PAYLOAD_UNREADABLE",
        "message": "空 payload",
        "details": {"kind": "image"},
    }


def test_unsupported_kind_returns_unsupported_media() -> None:
    out = extract_business_license(kind="bogus", payload=_tiny_png())
    assert out["code"] == "ETL_UNSUPPORTED_MEDIA"


def test_corrupt_bytes_returns_unreadable() -> None:
    out = extract_business_license(kind="image", payload=b"not-an-image")
    assert out["code"] == "ETL_PAYLOAD_UNREADABLE"


def test_vlm_timeout_maps_to_error_code() -> None:
    class Boom(VlmExtractor):
        def extract_license_fields(
            self, image_bytes: bytes, *, mime: str | None
        ) -> dict[str, Any]:
            raise VlmTimeoutError("upstream slow")

    out = extract_business_license(kind="image", payload=_tiny_png(), vlm=Boom())
    assert out["code"] == "ETL_VLM_TIMEOUT"
    assert out["details"]["retryable"] is True


def test_vlm_refused_maps_to_extract_failed() -> None:
    class Refuse(VlmExtractor):
        def extract_license_fields(
            self, image_bytes: bytes, *, mime: str | None
        ) -> dict[str, Any]:
            raise VlmRefusedError("bad layout")

    out = extract_business_license(kind="image", payload=_tiny_png(), vlm=Refuse())
    assert out["code"] == "ETL_EXTRACT_FAILED"


def test_invalid_vlm_shape_returns_extract_failed() -> None:
    class BadShape(VlmExtractor):
        def extract_license_fields(
            self, image_bytes: bytes, *, mime: str | None
        ) -> dict[str, Any]:
            return {
                "document_type": "business_license"
            }  # missing extraction_confidence

    out = extract_business_license(kind="image", payload=_tiny_png(), vlm=BadShape())
    assert out["code"] == "ETL_EXTRACT_FAILED"
    assert "validation" in (out.get("details") or {})


def test_xlsx_kind_not_supported_in_pov_path() -> None:
    out = extract_business_license(kind="xlsx", payload=b"PK\x03\x04")
    assert out["code"] == "ETL_UNSUPPORTED_MEDIA"


def test_stub_extractor_class_usable_directly() -> None:
    stub = StubVlmExtractor()
    raw = stub.extract_license_fields(_tiny_png(), mime="image/png")
    validate_business_license(raw)
