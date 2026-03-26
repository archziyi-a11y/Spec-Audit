from __future__ import annotations

import posixpath
import uuid
from collections.abc import Callable
from pathlib import Path
from typing import Any
from zipfile import BadZipFile, ZipFile

MAX_ARCHIVE_BYTES = 30 * 1024 * 1024

PathPayloadResolver = Callable[[dict[str, Any]], bytes | None]


def _guess_document_type_hint(normalized_path: str) -> str | None:
    path = normalized_path.lower()
    if "营业执照" in normalized_path or "business_license" in path:
        return "business_license"
    if (
        "身份证" in normalized_path
        or "id_card" in path
        or "id-card" in path
        or "idcard" in path
    ):
        return "id_card"
    if "租赁" in normalized_path or "lease" in path:
        return "lease_contract"
    if "产权" in normalized_path or "property" in path:
        return "property_rights"
    if "财务报表" in normalized_path or "financial" in path:
        return "financial_statement"
    if "纳税申报" in normalized_path or "tax_return" in path:
        return "tax_return"
    if "完税" in normalized_path or "tax_payment" in path:
        return "tax_payment_certificate"
    if "开票额度" in normalized_path or "invoicing" in path:
        return "tax_invoicing_limit_screenshot"
    if "交易" in normalized_path or "transaction" in path:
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
        if rel.startswith("__MACOSX/"):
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

