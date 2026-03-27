"""
宿主目录 / zip → ``qualification_submission`` + ``resolve_payload``（F-SKL-002）。

逻辑与 ``specaudit.web.zip_import`` 对齐，供 Skill 在无 FastAPI 依赖下复用；
合并期 Integrator 可将 web 改为从本模块 re-export 以去重。
"""

from __future__ import annotations

import os
import posixpath
import uuid
from collections.abc import Callable
from pathlib import Path
from typing import Any
from zipfile import BadZipFile, ZipFile

# 默认 100MB；与 web/zip_import 一致
_bytes_env = os.environ.get("SPECAUDIT_MAX_ARCHIVE_BYTES")
if _bytes_env:
    MAX_ARCHIVE_BYTES = max(1, int(_bytes_env, 10))
else:
    _mb = int(os.environ.get("SPECAUDIT_MAX_ARCHIVE_MB", "100"), 10)
    MAX_ARCHIVE_BYTES = max(1, _mb) * 1024 * 1024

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


def _collect_file_entries(
    root: Path,
    *,
    source_hint: str,
    skip_names: frozenset[str] | None = None,
) -> list[dict[str, Any]]:
    skip = skip_names or frozenset()
    files: list[dict[str, Any]] = []
    for file_path in sorted(root.rglob("*")):
        if not file_path.is_file() or file_path.name in skip:
            continue
        rel = file_path.relative_to(root).as_posix()
        if rel.startswith("__MACOSX/"):
            continue
        entry: dict[str, Any] = {
            "file_id": f"f-{uuid.uuid4().hex[:8]}",
            "kind": _guess_kind(rel),
            "payload_ref": rel,
            "source_hint": source_hint,
        }
        if (hint := _guess_document_type_hint(rel)) is not None:
            entry["document_type_hint"] = hint
        files.append(entry)
    return files


def _make_path_resolver(root: Path) -> PathPayloadResolver:
    def _resolve_payload(file_entry: dict[str, Any]) -> bytes | None:
        payload_ref = file_entry.get("payload_ref", "")
        normalized = posixpath.normpath(payload_ref).replace("\\", "/")
        if normalized.startswith("../") or normalized.startswith("/"):
            return None
        target = root / normalized
        if target.suffix.lower() == ".wedrive":
            return None
        if not target.exists() or not target.is_file():
            return None
        try:
            return target.read_bytes()
        except OSError:
            return None

    return _resolve_payload


def submission_from_directory(
    root: Path,
    *,
    supplier_label: str | None = None,
) -> tuple[dict[str, Any], PathPayloadResolver]:
    """
    将已展开的材料包目录转为 ``qualification_submission`` 与 ``resolve_payload``。

    - 空目录：``ValueError(\"no_files\")``，上层可映射 ``SKL_INVALID_REQUEST``。
    - ``.wedrive``：resolver 返回 ``None`` → ETL ``ETL_PAYLOAD_UNREADABLE``。
    """
    root = root.resolve()
    files = _collect_file_entries(root, source_hint="directory")
    if not files:
        raise ValueError("no_files")
    submission: dict[str, Any] = {
        "submission_id": str(uuid.uuid4()),
        "files": files,
    }
    if supplier_label is not None:
        submission["supplier_label"] = supplier_label
    return submission, _make_path_resolver(root)


def unpack_zip_to_submission(
    zip_bytes: bytes,
    extracted_root: Path,
) -> tuple[dict[str, Any], PathPayloadResolver]:
    """与 ``web.zip_import.unpack_zip_to_submission`` 行为一致（zip → submission）。"""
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

    files = _collect_file_entries(
        extracted_root,
        source_hint="zip",
        skip_names=frozenset({"archive.zip"}),
    )
    if not files:
        raise ValueError("archive_no_files")

    submission: dict[str, Any] = {"submission_id": str(uuid.uuid4()), "files": files}
    return submission, _make_path_resolver(extracted_root)
