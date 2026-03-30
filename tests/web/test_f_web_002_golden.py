"""F-WEB-002 web：固定 optional_context 的稳定性与味之轩等价夹具。

未打桩：样例 zip 双请求，verdict/rule 集一致。
打桩 ETL：bundle 来自 reasoning 夹具 mizhi_zuo_pass，HTTP 链仍应 pass。
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import pytest
from fastapi.testclient import TestClient

from specaudit.web.app import app

# 与 `tests/reasoning/test_f_rsn_002.py` 味之轩金标准对齐的审核上下文
F_WEB_002_OPTIONAL_CONTEXT: dict[str, Any] = {
    "audit_as_of_date": "2026-03-25",
    "four_flows_strictness": "strict",
}

ZIP_FIXTURE = Path(__file__).parent / "fixtures" / "sample-material-qualification.zip"


@pytest.fixture(autouse=True)
def _ensure_sample_zip_fixture() -> None:
    """与 test_audit_api 共用同一样例 zip；若不存在则生成最小汇通结构包。"""
    if ZIP_FIXTURE.is_file():
        return
    from tests.web.test_audit_api import _ensure_zip_fixture_bytes

    _ensure_zip_fixture_bytes()


def _client() -> TestClient:
    return TestClient(app)


def _rule_id_multiset(audit_result: dict[str, Any]) -> list[str]:
    violations = audit_result.get("rule_violations") or []
    return sorted(v.get("rule_id") or "" for v in violations)


def _audit_core(audit_result: dict[str, Any]) -> dict[str, Any]:
    """去掉每次运行变化的字段，便于稳定性比对。"""
    return {
        "verdict": audit_result.get("verdict"),
        "hard_missing": audit_result.get("hard_missing"),
        "rule_violation_rule_ids": _rule_id_multiset(audit_result),
    }


def test_multipart_fixed_optional_context_repeatable() -> None:
    """同一样例 zip + 固定 optional_context：连续两次 HTTP 调用，业务结论一致。"""
    client = _client()
    oc = json.dumps(F_WEB_002_OPTIONAL_CONTEXT, ensure_ascii=False)
    files = {"archive": (ZIP_FIXTURE.name, ZIP_FIXTURE.read_bytes(), "application/zip")}
    data = {"optional_context": oc}

    r1 = client.post("/v1/audit/qualifications", files=files, data=data)
    r2 = client.post("/v1/audit/qualifications", files=files, data=data)
    assert r1.status_code == 200
    assert r2.status_code == 200
    b1 = r1.json()
    b2 = r2.json()
    assert "audit_result" in b1 and "audit_result" in b2
    assert _audit_core(b1["audit_result"]) == _audit_core(b2["audit_result"])


def test_multipart_mizhi_fixture_bundle_passes_via_etl_stub(monkeypatch: Any) -> None:
    """解压+submission 后 ETL 换为味之轩 bundle；expect pass×2。"""
    mizhi_path = (
        Path(__file__).resolve().parent.parent
        / "reasoning"
        / "fixtures"
        / "qualification_bundle_mizhi_zuo_pass.json"
    )
    bundle = json.loads(mizhi_path.read_text(encoding="utf-8"))

    import specaudit.web.routes.audit as audit_route

    def _stub_extract(
        submission: dict[str, Any],
        *,
        resolve_payload: Any,
        vlm: Any = None,
        optional_context: Any = None,
    ) -> dict[str, Any]:
        _ = submission
        _ = resolve_payload
        _ = vlm
        _ = optional_context
        return bundle

    monkeypatch.setattr(audit_route, "extract_qualification_bundle", _stub_extract)

    client = _client()
    oc = json.dumps(F_WEB_002_OPTIONAL_CONTEXT, ensure_ascii=False)
    files = {"archive": (ZIP_FIXTURE.name, ZIP_FIXTURE.read_bytes(), "application/zip")}
    data = {"optional_context": oc}

    out1 = client.post("/v1/audit/qualifications", files=files, data=data).json()
    out2 = client.post("/v1/audit/qualifications", files=files, data=data).json()
    for body in (out1, out2):
        assert "skill_error" not in body
        ar = body["audit_result"]
        assert ar["verdict"] == "pass"
        assert ar.get("hard_missing") is None
        assert ar.get("rule_violations") is None
    assert _audit_core(out1["audit_result"]) == _audit_core(out2["audit_result"])
