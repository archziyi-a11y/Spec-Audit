from __future__ import annotations

import io

from openpyxl import Workbook

from specaudit.etl.bundle import extract_qualification_bundle


def _xlsx_bytes_for_balance_sheet() -> bytes:
    wb = Workbook()
    ws = wb.active
    ws.title = "资产负债表"
    ws["A1"] = "单位名称"
    ws["B1"] = "广东史大腿粮油食品有限公司"
    ws["A2"] = "期间"
    ws["B2"] = "2023年度"
    ws["A4"] = "资产总计"
    ws["B4"] = 123456
    buf = io.BytesIO()
    wb.save(buf)
    return buf.getvalue()


def test_financial_statement_xlsx_structured_parse_minimum_fields() -> None:
    payload = _xlsx_bytes_for_balance_sheet()
    file_entry = {
        "file_id": "f1",
        "kind": "xlsx",
        "document_type_hint": "financial_statement",
        "source_hint": "财务报表-2023年度-资产负债表.xlsx",
        "payload_ref": {"inline_bytes": True},
    }
    submission = {
        "submission_id": "00000000-0000-0000-0000-000000000000",
        "files": [file_entry],
    }

    def resolve_payload(fe: dict) -> bytes:
        assert fe["file_id"] == "f1"
        return payload

    out = extract_qualification_bundle(submission, resolve_payload=resolve_payload)
    rec = out["extractions"][0]
    assert rec["document_type"] == "financial_statement"
    structured = rec["structured"]
    assert structured["entity_name"] == "广东史大腿粮油食品有限公司"
    assert structured["statement_kind"] == "balance_sheet"
    assert structured["period_bucket"] == "prior_year"
    assert 0.0 <= float(structured["extraction_confidence"]) <= 1.0

