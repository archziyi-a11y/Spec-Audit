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


def test_guess_hint_license_and_lease_folder_prefers_lease() -> None:
    """目录名同时含「营业执照」与租赁语义时须标 lease，避免误标 business_license。"""
    rel = (
        "广东史大腿粮油食品有限公司/01 企业及法人的基本信息/"
        "02营业执照+实际经营地租赁合同/某材料.pdf"
    )
    assert _guess_document_type_hint(rel) == "lease_contract"


def test_guess_document_type_hint_weizhixuan_paths() -> None:
    """味之轩材料包：同目录存款账户信息、动物检疫目录。"""
    assert (
        _guess_document_type_hint(
            "味之轩材料/企业信息/营业执照/基本存款账户信息.jpg"
        )
        == "other"
    )
    assert (
        _guess_document_type_hint("味之轩材料/动物检疫证明/0.jpg") == "other"
    )
    assert (
        _guess_document_type_hint(
            "味之轩材料/企业信息/营业场所租赁合同/租赁合同.pdf"
        )
        == "lease_contract"
    )


def test_guess_document_type_hint_huitong_paths() -> None:
    """汇通材料包：法人身份证合并扫描、租房合同子目录、系统子账号须先于「交易」匹配。"""
    assert (
        _guess_document_type_hint(
            "汇通-刘毅-粮油-拼多多材料包/01 企业及法人的基本信息/"
            "01法人身份证/营业执照+身份证信息.pdf"
        )
        == "id_card"
    )
    assert (
        _guess_document_type_hint(
            "汇通-刘毅-粮油-拼多多材料包/01 企业及法人的基本信息/"
            "02营业执照+实际经营地租赁合同/实际经营地租赁合同/租房合同/x.jpg"
        )
        == "lease_contract"
    )
    assert (
        _guess_document_type_hint(
            "汇通-刘毅-粮油-拼多多材料包/02 交易信息/04系统子账号/占位.xlsx"
        )
        == "system_subaccount_evidence"
    )


def test_guess_document_type_hint_shidatui_same_folder_distinct_by_file_name() -> None:
    """史大腿：同一目录下执照/租赁/产权并列时按文件名区分（真机 zip 路径）。"""
    base = (
        "广东史大腿粮油食品有限公司/01 企业及法人的基本信息/"
        "02营业执照+实际经营地租赁合同/"
    )
    assert _guess_document_type_hint(base + "产权证明.pdf") == "property_rights"
    assert _guess_document_type_hint(base + "租赁合同.pdf") == "lease_contract"
    assert (
        _guess_document_type_hint(base + "广东史大腿营业执照扫描件.pdf")
        == "business_license"
    )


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

