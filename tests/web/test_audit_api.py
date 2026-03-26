from __future__ import annotations

from io import BytesIO
from pathlib import Path
from zipfile import ZipFile

from fastapi.testclient import TestClient
from PIL import Image

from specaudit.web.app import app

ZIP_FIXTURE_PATH = (
    Path(__file__).parent / "fixtures" / "sample-material-qualification.zip"
)


def _tiny_png() -> bytes:
    buf = BytesIO()
    Image.new("RGB", (2, 2), color=(220, 220, 220)).save(buf, format="PNG")
    return buf.getvalue()


def _sample_zip_bytes() -> bytes:
    out = BytesIO()
    with ZipFile(out, "w") as zf:
        zf.writestr(
            "汇通-刘毅-粮油-拼多多材料包/01 企业及法人的基本信息/"
            "02营业执照+实际经营地租赁合同/license.png",
            _tiny_png(),
        )
        zf.writestr(
            "汇通-刘毅-粮油-拼多多材料包/01 企业及法人的基本信息/"
            "01法人身份证/id-card.png",
            _tiny_png(),
        )
    return out.getvalue()


def _ensure_zip_fixture_bytes() -> bytes:
    if ZIP_FIXTURE_PATH.exists():
        return ZIP_FIXTURE_PATH.read_bytes()
    zip_bytes = _sample_zip_bytes()
    ZIP_FIXTURE_PATH.parent.mkdir(parents=True, exist_ok=True)
    ZIP_FIXTURE_PATH.write_bytes(zip_bytes)
    return zip_bytes


def test_multipart_zip_returns_audit_result() -> None:
    client = TestClient(app)
    response = client.post(
        "/v1/audit/qualifications",
        files={
            "archive": (
                ZIP_FIXTURE_PATH.name,
                _ensure_zip_fixture_bytes(),
                "application/zip",
            )
        },
    )
    assert response.status_code == 200
    body = response.json()
    assert "audit_result" in body
    assert "skill_error" not in body
    assert body["audit_result"]["verdict"] in {
        "pass",
        "fail",
        "needs_manual_review",
    }


def test_json_path_returns_audit_result() -> None:
    client = TestClient(app)
    response = client.post(
        "/v1/audit/qualifications",
        json={
            "documents": [{"kind": "image", "payload_ref": "inline://demo-license-image"}],
            "locale": "zh-CN",
        },
    )
    assert response.status_code == 200
    body = response.json()
    assert "audit_result" in body
    assert "skill_error" not in body

