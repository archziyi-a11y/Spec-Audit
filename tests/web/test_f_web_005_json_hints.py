"""F-WEB-005：JSON 路径将 per-file hint 传入 ETL submission。"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import pytest
from fastapi.testclient import TestClient

from specaudit.web.app import app


@pytest.fixture
def mizhi_bundle() -> dict[str, Any]:
    p = (
        Path(__file__).resolve().parent.parent
        / "reasoning"
        / "fixtures"
        / "qualification_bundle_mizhi_zuo_pass.json"
    )
    return json.loads(p.read_text(encoding="utf-8"))


def test_json_post_passes_hints_to_extract_submission(
    monkeypatch: Any,
    mizhi_bundle: dict[str, Any],
) -> None:
    import specaudit.web.routes.audit as audit_route

    captured: dict[str, Any] = {}

    def _stub_extract(
        submission: dict[str, Any],
        *,
        resolve_payload: Any,
        vlm: Any = None,
        optional_context: Any = None,
    ) -> dict[str, Any]:
        _ = resolve_payload
        _ = vlm
        _ = optional_context
        captured["submission"] = submission
        return mizhi_bundle

    monkeypatch.setattr(audit_route, "extract_qualification_bundle", _stub_extract)

    client = TestClient(app)
    body = {
        "documents": [
            {
                "kind": "image",
                "payload_ref": "inline://x",
                "document_type_hint": "business_license",
                "source_hint": "operator-ui",
            }
        ],
    }
    r = client.post("/v1/audit/qualifications", json=body)
    assert r.status_code == 200
    assert "audit_result" in r.json()
    sub = captured["submission"]
    fe = sub["files"][0]
    assert fe["document_type_hint"] == "business_license"
    assert fe["source_hint"] == "operator-ui"


def test_json_post_default_source_hint_json_when_omitted(
    monkeypatch: Any,
    mizhi_bundle: dict[str, Any],
) -> None:
    import specaudit.web.routes.audit as audit_route

    captured: dict[str, Any] = {}

    def _stub_extract(
        submission: dict[str, Any],
        *,
        resolve_payload: Any,
        vlm: Any = None,
        optional_context: Any = None,
    ) -> dict[str, Any]:
        _ = resolve_payload
        _ = vlm
        _ = optional_context
        captured["submission"] = submission
        return mizhi_bundle

    monkeypatch.setattr(audit_route, "extract_qualification_bundle", _stub_extract)

    client = TestClient(app)
    body = {
        "documents": [
            {
                "kind": "image",
                "payload_ref": "inline://x",
                "document_type_hint": "id_card",
            }
        ],
    }
    r = client.post("/v1/audit/qualifications", json=body)
    assert r.status_code == 200
    assert captured["submission"]["files"][0]["source_hint"] == "json"
