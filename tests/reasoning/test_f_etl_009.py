"""F-ETL-009：ETL error_envelope → audit_result 多文件 ``etl_per_file_errors`` 展开。"""

from __future__ import annotations

from specaudit.reasoning.audit import audit_from_reasoning_input


def test_etl_extract_failed_multi_hard_missing_from_details() -> None:
    out = audit_from_reasoning_input(
        {
            "etl_error": {
                "code": "ETL_EXTRACT_FAILED",
                "message": "多文档抽取汇总失败",
                "details": {
                    "etl_per_file_errors": [
                        {
                            "message": "file a：VLM 拒绝",
                            "file_id": "a",
                        },
                        {
                            "message": "file b：版式不匹配",
                            "file_id": "b",
                            "code": "ILLEGIBLE_SCAN",
                        },
                    ],
                },
            },
        },
    )
    assert out["verdict"] == "needs_manual_review"
    hm = out.get("hard_missing") or []
    assert len(hm) == 2
    assert hm[0]["code"] == "ILLEGIBLE_SCAN"
    assert hm[1]["code"] == "ILLEGIBLE_SCAN"
    d0 = hm[0].get("details") or {}
    assert d0.get("etl_code") == "ETL_EXTRACT_FAILED"
    assert isinstance(d0.get("etl_per_file_errors"), list)
    assert len(d0["etl_per_file_errors"]) == 2
    assert hm[1].get("details", {}).get("file_id") == "b"


def test_etl_vlm_timeout_multi_hard_missing() -> None:
    out = audit_from_reasoning_input(
        {
            "etl_error": {
                "code": "ETL_VLM_TIMEOUT",
                "message": "汇总超时",
                "details": {
                    "etl_per_file_errors": [
                        {"message": "t1", "file_id": "x"},
                        {"message": "t2", "file_id": "y"},
                    ],
                },
            },
        },
    )
    hm = out.get("hard_missing") or []
    assert len(hm) == 2
    assert all(h.get("code") == "ILLEGIBLE_SCAN" for h in hm)


def test_etl_payload_unreadable_multi_hard_missing_fail_verdict() -> None:
    out = audit_from_reasoning_input(
        {
            "etl_error": {
                "code": "ETL_PAYLOAD_UNREADABLE",
                "message": "不可读汇总",
                "details": {
                    "etl_per_file_errors": [
                        {"message": "空 payload", "file_id": "p1"},
                        {"message": "解析异常", "file_id": "p2"},
                    ],
                },
            },
        },
    )
    assert out["verdict"] == "fail"
    hm = out.get("hard_missing") or []
    assert len(hm) == 2
    assert all(h.get("code") == "DOC_TYPE_UNKNOWN" for h in hm)


def test_etl_per_file_errors_single_entry_falls_back_to_one_hard_missing() -> None:
    """仅一条子诊断时不展开，保持单条 hard_missing（向后兼容）。"""
    out = audit_from_reasoning_input(
        {
            "etl_error": {
                "code": "ETL_EXTRACT_FAILED",
                "message": "单文件",
                "details": {
                    "etl_per_file_errors": [
                        {"message": "only one", "file_id": "z"},
                    ],
                },
            },
        },
    )
    hm = out.get("hard_missing") or []
    assert len(hm) == 1


def test_unknown_etl_code_multi_hard_missing() -> None:
    out = audit_from_reasoning_input(
        {
            "etl_error": {
                "code": "ETL_FUTURE_CODE",
                "message": "占位",
                "details": {
                    "etl_per_file_errors": [
                        {"message": "u1"},
                        {"message": "u2"},
                    ],
                },
            },
        },
    )
    hm = out.get("hard_missing") or []
    assert len(hm) == 2
