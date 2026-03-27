"""F-SKL-002：材料包 → submission、负例与 ETL bundle 全链路。"""

from __future__ import annotations

import io
import uuid
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZipFile

import pytest
from openpyxl import Workbook
from PIL import Image

from specaudit.etl import extract_qualification_bundle
from specaudit.openclaw_skill import (
    skill_error,
    submission_from_directory,
    unpack_zip_to_submission,
)
from specaudit.openclaw_skill.submission_build import _guess_document_type_hint
from specaudit.web.zip_import import (
    unpack_zip_to_submission as web_unpack_zip_to_submission,
)


def _tiny_png() -> bytes:
    buf = io.BytesIO()
    Image.new("RGB", (2, 2), color=(200, 200, 200)).save(buf, format="PNG")
    return buf.getvalue()


def _minimal_xlsx_bytes() -> bytes:
    wb = Workbook()
    ws = wb.active
    ws.title = "资产负债表"
    ws["A1"] = "单位名称"
    ws["B1"] = "测试公司"
    buf = io.BytesIO()
    wb.save(buf)
    return buf.getvalue()


def test_empty_directory_raises_no_files() -> None:
    with TemporaryDirectory() as td:
        root = Path(td)
        with pytest.raises(ValueError, match="no_files"):
            submission_from_directory(root)


def test_skill_error_shape_matches_contract() -> None:
    out = skill_error("SKL_INVALID_REQUEST", "no files", {"reason": "no_files"})
    assert "audit_result" not in out
    assert out["skill_error"]["code"] == "SKL_INVALID_REQUEST"
    assert out["skill_error"]["details"]["reason"] == "no_files"


def test_wedrive_placeholder_resolver_none_etl_unreadable() -> None:
    with TemporaryDirectory() as td:
        root = Path(td)
        stub = root / "外链.wedrive"
        stub.write_text("wedrive://stub", encoding="utf-8")
        sub, resolver = submission_from_directory(root)
        fe = sub["files"][0]
        assert resolver(fe) is None
        bundle = extract_qualification_bundle(sub, resolve_payload=resolver)
        ex = bundle["extractions"][0]
        err = ex["structured"]["etl_error"]
        assert err["code"] == "ETL_PAYLOAD_UNREADABLE"


def test_missing_payload_path_etl_unreadable() -> None:
    sub = {
        "submission_id": str(uuid.uuid4()),
        "files": [
            {
                "file_id": "x",
                "kind": "image",
                "payload_ref": "nope/not-there.png",
                "source_hint": "test",
            }
        ],
    }

    def _res(_: dict) -> bytes | None:
        return None

    bundle = extract_qualification_bundle(sub, resolve_payload=_res)
    code = bundle["extractions"][0]["structured"]["etl_error"]["code"]
    assert code == "ETL_PAYLOAD_UNREADABLE"


def test_unpack_matches_web_zip_semantics() -> None:
    buf = io.BytesIO()
    with ZipFile(buf, "w") as zf:
        zf.writestr(
            "包/01/营业执照/license.png",
            _tiny_png(),
        )
    zip_bytes = buf.getvalue()
    with TemporaryDirectory() as t1, TemporaryDirectory() as t2:
        p1 = Path(t1)
        p2 = Path(t2)
        a, _ = unpack_zip_to_submission(zip_bytes, p1)
        b, _ = web_unpack_zip_to_submission(zip_bytes, p2)
        sa = sorted((f["payload_ref"], f["kind"]) for f in a["files"])
        sb = sorted((f["payload_ref"], f["kind"]) for f in b["files"])
        assert sa == sb


def test_directory_financial_xlsx_etl_bundle() -> None:
    with TemporaryDirectory() as td:
        # rel 路径须含「财务报表」等关键词，否则仅文件名「资产负债表」无法命中 hint
        root = Path(td) / "材料包"
        root.mkdir()
        sub = root / "财务报表"
        sub.mkdir()
        xlsx_path = sub / "资产负债表.xlsx"
        xlsx_path.write_bytes(_minimal_xlsx_bytes())
        sub, resolver = submission_from_directory(root, supplier_label="材料包")
        assert sub.get("supplier_label") == "材料包"
        fe = sub["files"][0]
        assert fe["kind"] == "xlsx"
        assert fe["document_type_hint"] == "financial_statement"
        bundle = extract_qualification_bundle(sub, resolve_payload=resolver)
        rec = bundle["extractions"][0]
        assert rec["document_type"] == "financial_statement"
        assert "structured" in rec


def test_zip_full_pipeline_audit_result_shape() -> None:
    buf = io.BytesIO()
    with ZipFile(buf, "w") as zf:
        zf.writestr("材料/执照.png", _tiny_png())
    with TemporaryDirectory() as td:
        sub, resolver = unpack_zip_to_submission(buf.getvalue(), Path(td))
        bundle = extract_qualification_bundle(sub, resolve_payload=resolver)
        assert len(bundle["extractions"]) == 1
        assert bundle["submission_id"] == sub["submission_id"]


def test_guess_hint_financial_from_path() -> None:
    path = "foo/财务报表-2023/foo.xlsx"
    assert _guess_document_type_hint(path) == "financial_statement"
