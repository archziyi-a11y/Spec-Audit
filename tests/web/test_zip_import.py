from __future__ import annotations

from io import BytesIO
from zipfile import ZipFile

from specaudit.web.zip_import import _guess_document_type_hint, unpack_zip_to_submission


def _tiny_zip_with_paths(paths: list[str]) -> bytes:
    out = BytesIO()
    with ZipFile(out, "w") as zf:
        for rel in paths:
            zf.writestr(rel, b"x")
    return out.getvalue()


def test_guess_document_type_hint_matches_weizhixuan_paths() -> None:
    assert (
        _guess_document_type_hint("味之轩材料/企业信息/营业执照/营业执照.jpg")
        == "business_license"
    )
    assert (
        _guess_document_type_hint("味之轩材料/企业信息/营业场所租赁合同/租赁合同.pdf")
        == "lease_contract"
    )
    assert (
        _guess_document_type_hint("味之轩材料/法人及实控人/身份证正反面/叶云辉身份证正面.jpg")
        == "id_card"
    )
    assert (
        _guess_document_type_hint("味之轩材料/交易信息/财务报表/佛山市味之轩食品供应链有限公司_利润表_202501至202512.pdf")
        == "financial_statement"
    )
    assert (
        _guess_document_type_hint("味之轩材料/税务合规情况/纳税申报表及完税证明/2025.12增值税及附加税费申报表.pdf")
        == "tax_return"
    )
    assert (
        _guess_document_type_hint("味之轩材料/税务合规情况/纳税申报表及完税证明/税收完税证明2024.9.pdf")
        == "tax_payment_certificate"
    )
    assert (
        _guess_document_type_hint("味之轩材料/税务合规情况/税务开票额度截图/税务开票额度截图.png")
        == "tax_invoicing_limit_screenshot"
    )
    assert (
        _guess_document_type_hint("味之轩材料/交易信息/物流签到码.pdf")
        == "transaction_chain_document"
    )


def test_unpack_zip_to_submission_ignores_os_metadata_files(tmp_path) -> None:
    zip_bytes = _tiny_zip_with_paths(
        [
            "__MACOSX/._ignore.txt",
            "味之轩材料/.DS_Store",
            "味之轩材料/企业信息/营业执照/营业执照.jpg",
            "味之轩材料/税务合规情况/税务开票额度截图/税务开票额度截图.png",
        ]
    )
    submission, _ = unpack_zip_to_submission(zip_bytes, tmp_path)
    files = submission["files"]
    assert len(files) == 2
    assert {entry["document_type_hint"] for entry in files} == {
        "business_license",
        "tax_invoicing_limit_screenshot",
    }

