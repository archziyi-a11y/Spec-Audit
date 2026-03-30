from __future__ import annotations

import os
import posixpath
import uuid
from collections.abc import Callable
from pathlib import Path
from typing import Any
from zipfile import BadZipFile, ZipFile

# 默认 100MB；示例材料包常超过旧版 30MB 上限。
# 优先 SPECAUDIT_MAX_ARCHIVE_BYTES（字节）；否则 SPECAUDIT_MAX_ARCHIVE_MB（默认 100）。
_bytes_env = os.environ.get("SPECAUDIT_MAX_ARCHIVE_BYTES")
if _bytes_env:
    MAX_ARCHIVE_BYTES = max(1, int(_bytes_env, 10))
else:
    _mb = int(os.environ.get("SPECAUDIT_MAX_ARCHIVE_MB", "100"), 10)
    MAX_ARCHIVE_BYTES = max(1, _mb) * 1024 * 1024

PathPayloadResolver = Callable[[dict[str, Any]], bytes | None]


def _guess_document_type_hint(normalized_path: str) -> str | None:
    path = normalized_path.lower()
    file_name = normalized_path.rsplit("/", 1)[-1]
    # 同一文件夹内可能并列「执照 / 租赁 / 产权」多类 PDF；
    # 常见「营业执照+实际经营地租赁合同」类组合目录，仅靠路径会单一误标；
    # 文件名信号优先于路径。
    if "产权证明" in file_name or "产权证" in file_name or "不动产权" in file_name:
        return "property_rights"
    if "租赁合同" in file_name or "租赁协议" in file_name:
        return "lease_contract"
    # 汇通等：「营业执照+身份证信息」合并扫描件，勿标成 business_license。
    if (
        "身份证信息" in file_name
        or ("身份证" in file_name and "营业执照" in file_name)
    ):
        return "id_card"
    # 味之轩等：与执照同目录的「基本存款账户信息」勿标 business_license；
    # hint 须落在 DOCUMENT_TYPE_IDS。
    if "基本存款账户" in file_name or "开户许可证" in file_name:
        return "other"
    if "营业执照" in file_name:
        return "business_license"
    # 组合目录（如「营业执照+实际经营地租赁合同」）同时含「营业执照」与租赁语义；
    # 必须先于下方「营业执照」路径规则，否则整目录被标成 business_license。
    if (
        "租赁合同" in normalized_path
        or "实际经营地" in normalized_path
        or "经营地租赁" in normalized_path
        or "租房合同" in normalized_path
        or "租房付款" in normalized_path
        or "租房缴费" in normalized_path
    ):
        return "lease_contract"
    if (
        "营业执照" in normalized_path
        or "business_license" in path
        or "企业信息/营业执照" in normalized_path
    ):
        return "business_license"
    if (
        "身份证" in normalized_path
        or "法人及实控人" in normalized_path
        or "id_card" in path
        or "id-card" in path
        or "idcard" in path
    ):
        return "id_card"
    if (
        "租赁" in normalized_path
        or "lease" in path
        or "营业场所" in normalized_path
    ):
        return "lease_contract"
    if "产权" in normalized_path or "property" in path:
        return "property_rights"
    if (
        "财务报表" in normalized_path
        or "financial" in path
        or "利润表" in normalized_path
        or "资产负债表" in normalized_path
    ):
        return "financial_statement"
    # 味之轩等：独立「动物检疫证明」目录；catalog 无专项类型时用 other 便于走通用抽取。
    if "动物检疫" in normalized_path or "检疫证明" in normalized_path:
        return "other"
    if (
        "完税证明" in file_name
        or "tax_payment" in path
    ):
        return "tax_payment_certificate"
    if (
        "纳税申报" in normalized_path
        or "申报表" in normalized_path
        or "tax_return" in path
    ):
        return "tax_return"
    if (
        "开票额度" in normalized_path
        or "开票截图" in normalized_path
        or "invoicing" in path
    ):
        return "tax_invoicing_limit_screenshot"
    # 须在广义「交易」之前：路径含「交易信息」时否则会误标为 transaction_chain。
    if (
        "系统子账号" in normalized_path
        or "子账号" in normalized_path
        or "subaccount" in path
    ):
        return "system_subaccount_evidence"
    if (
        "交易" in normalized_path
        or "transaction" in path
        or "全业务链条" in normalized_path
        or "物流签到码" in normalized_path
    ):
        return "transaction_chain_document"
    return None


def _guess_kind(path: str) -> str:
    ext = Path(path).suffix.lower()
    if ext in {".jpg", ".jpeg", ".png", ".bmp", ".webp", ".gif"}:
        return "image"
    if ext == ".pdf":
        return "pdf_page"
    if ext in {".xlsx", ".xls"}:
        return "xlsx"
    return "other"


def _should_ignore_path(rel_path: str) -> bool:
    parts = [part for part in rel_path.split("/") if part]
    if any(part.startswith("__MACOSX") for part in parts):
        return True
    basename = parts[-1] if parts else ""
    return basename in {".DS_Store", "Thumbs.db", "desktop.ini"}


def unpack_zip_to_submission(
    zip_bytes: bytes,
    extracted_root: Path,
) -> tuple[dict[str, Any], PathPayloadResolver]:
    if len(zip_bytes) > MAX_ARCHIVE_BYTES:
        raise ValueError("archive_too_large")
    if len(zip_bytes) == 0:
        raise ValueError("archive_empty")

    archive_path = extracted_root / "archive.zip"
    archive_path.write_bytes(zip_bytes)

    try:
        with ZipFile(archive_path, "r") as zip_file:
            zip_file.extractall(extracted_root)
    except BadZipFile as exc:
        raise ValueError("archive_invalid_zip") from exc

    files: list[dict[str, Any]] = []
    for file_path in sorted(extracted_root.rglob("*")):
        if not file_path.is_file() or file_path.name == "archive.zip":
            continue
        rel = file_path.relative_to(extracted_root).as_posix()
        if _should_ignore_path(rel):
            continue
        files.append(
            {
                "file_id": f"f-{uuid.uuid4().hex[:8]}",
                "kind": _guess_kind(rel),
                "payload_ref": rel,
                "source_hint": "zip",
                **(
                    {"document_type_hint": hint}
                    if (hint := _guess_document_type_hint(rel)) is not None
                    else {}
                ),
            }
        )

    if not files:
        raise ValueError("archive_no_files")

    submission: dict[str, Any] = {"submission_id": str(uuid.uuid4()), "files": files}

    def _resolve_payload(file_entry: dict[str, Any]) -> bytes | None:
        payload_ref = file_entry.get("payload_ref", "")
        normalized = posixpath.normpath(payload_ref).replace("\\", "/")
        if normalized.startswith("../") or normalized.startswith("/"):
            return None
        target = extracted_root / normalized
        if target.suffix.lower() == ".wedrive":
            return None
        if not target.exists() or not target.is_file():
            return None
        try:
            return target.read_bytes()
        except OSError:
            return None

    return submission, _resolve_payload

