#!/usr/bin/env python3
"""
从 zip 材料包跑 ETL，打印每条 extraction 的 document_type / 是否 stub / 关键 structured 字段是否存在。

用法:
  python scripts/inspect_bundle_from_zip.py --env-only
  python scripts/inspect_bundle_from_zip.py path/to/味之轩材料.zip
  python scripts/inspect_bundle_from_zip.py path/to/包.zip --out reports/inspect.txt

说明: 仓库默认不包含大材料包；请将 zip 放在任意可读路径后传入。
Windows 下请勿用 PowerShell「python ... | Out-File」保存中文报告，请使用 --out 写入 UTF-8。
"""

from __future__ import annotations

import argparse
import contextlib
import io
import json
import os
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

# 保证可从仓库根导入；先加载 env.aliyun / env.volcengine 再 import specaudit
_REPO_ROOT = Path(__file__).resolve().parents[1]
if str(_REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(_REPO_ROOT))

import importlib.util

_loader_spec = importlib.util.spec_from_file_location(
    "local_env_loader",
    _REPO_ROOT / "scripts" / "local_env_loader.py",
)
assert _loader_spec and _loader_spec.loader
_local_env = importlib.util.module_from_spec(_loader_spec)
_loader_spec.loader.exec_module(_local_env)
_local_env.load_local_env_for_etl(_REPO_ROOT)

from specaudit.etl.cloud_ocr import reset_cloud_ocr_cache  # noqa: E402
from specaudit.etl.vlm_factory import reset_vlm_extractor_cache  # noqa: E402

reset_cloud_ocr_cache()
reset_vlm_extractor_cache()

from specaudit.etl import extract_qualification_bundle  # noqa: E402
from specaudit.etl.cloud_ocr import get_cloud_ocr_client  # noqa: E402
from specaudit.etl.vlm import StubVlmExtractor  # noqa: E402
from specaudit.etl.vlm_factory import get_vlm_extractor  # noqa: E402
from specaudit.web.zip_import import unpack_zip_to_submission  # noqa: E402


def _truthy_env(name: str) -> bool:
    return os.environ.get(name, "").strip().lower() in ("1", "true", "yes", "on")


def print_env_report() -> None:
    print("=== ETL 环境（与 docs/api/VLM_INTEGRATION.zh-CN.md、ALIYUN_OCR.zh-CN.md 一致）===\n")
    rows = [
        ("SPECAUDIT_ALIYUN_OCR_ENABLED", os.environ.get("SPECAUDIT_ALIYUN_OCR_ENABLED", "(unset)")),
        ("ALIBABA_CLOUD_ACCESS_KEY_ID", "set" if os.environ.get("ALIBABA_CLOUD_ACCESS_KEY_ID") else "(unset)"),
        ("SPECAUDIT_VLM_ENABLED", os.environ.get("SPECAUDIT_VLM_ENABLED", "(unset)")),
        ("SPECAUDIT_OPENAI_API_KEY / OPENAI_API_KEY", "set" if (os.environ.get("SPECAUDIT_OPENAI_API_KEY") or os.environ.get("OPENAI_API_KEY")) else "(unset)"),
        ("SPECAUDIT_XLSX_VLM_FALLBACK_ENABLED", os.environ.get("SPECAUDIT_XLSX_VLM_FALLBACK_ENABLED", "(unset)")),
    ]
    for k, v in rows:
        print(f"  {k}: {v}")

    c = get_cloud_ocr_client()
    v = get_vlm_extractor()
    print("\n=== 进程内实际解析结果 ===")
    print(f"  get_cloud_ocr_client(): {type(c).__name__ if c else 'None'}")
    print(
        "  get_vlm_extractor(): "
        f"{'OpenAiVisionExtractor(真实)' if not isinstance(v, StubVlmExtractor) else 'StubVlmExtractor(占位，不外呼)'}"
    )

    if c is None and not _truthy_env("SPECAUDIT_ALIYUN_OCR_ENABLED"):
        print("\n  → 阿里云专项 OCR 未启用：身份证/执照/产权证优先结构化路径不会走云 API。")
    if isinstance(v, StubVlmExtractor):
        print("  → VLM 为 Stub：非执照类/回退路径多为占位 structured 或最小字段。")


def _is_stub(structured: dict) -> bool:
    return bool(structured.get("stub")) or "pov_note" in structured


def key_field_presence(document_type: str, structured: dict) -> dict[str, bool]:
    """与 bundle_rules / 契约常见检查对齐的「是否存在」布尔表。"""
    s = structured or {}
    out: dict[str, bool] = {}
    if document_type == "id_card":
        out["has_front"] = bool(s.get("has_front"))
        out["has_back"] = bool(s.get("has_back"))
        vu = s.get("id_valid_until")
        out["id_valid_until_nonempty"] = isinstance(vu, str) and bool(vu.strip())
        role = s.get("holder_role") or s.get("person_role") or s.get("id_holder_role")
        out["role_hint"] = isinstance(role, str) and bool(role.strip())
    elif document_type == "lease_contract":
        out["lessee_name_nonempty"] = bool(
            str(s.get("lessee_name") or "").strip()
        )
        vu = s.get("valid_until")
        out["valid_until_nonempty"] = isinstance(vu, str) and bool(vu.strip())
    elif document_type == "property_rights":
        out["owner_name_nonempty"] = bool(str(s.get("owner_name") or "").strip())
        vu = s.get("valid_until")
        out["valid_until_nonempty"] = isinstance(vu, str) and bool(vu.strip())
    elif document_type == "transaction_chain_document":
        out["chain_index"] = s.get("chain_index") in (1, 2) or str(s.get("chain_index") or "") in ("1", "2")
        for k in ("contract_present", "invoice_present", "payment_present", "logistics_present"):
            out[k] = bool(s.get(k))
    elif document_type == "financial_statement":
        out["statement_kind"] = bool(str(s.get("statement_kind") or "").strip())
        out["period_bucket"] = s.get("period_bucket") in ("prior_year", "recent")
        out["entity_name"] = bool(str(s.get("entity_name") or "").strip())
    elif document_type.startswith("tax_") or document_type == "system_subaccount_evidence":
        out["period_bucket"] = s.get("period_bucket") in ("prior_year", "recent")
        if document_type == "system_subaccount_evidence":
            out["access_path_present"] = bool(s.get("access_path_present"))
    return out


def inspect_zip(zip_path: Path) -> None:
    data = zip_path.read_bytes()
    with TemporaryDirectory(prefix="specaudit-inspect-") as td:
        root = Path(td)
        submission, resolver = unpack_zip_to_submission(data, root)
        bundle = extract_qualification_bundle(submission, resolve_payload=resolver)

    exts = bundle.get("extractions") or []
    print(f"\n=== qualification_bundle 摘要（共 {len(exts)} 条 extraction）===\n")

    by_type: dict[str, int] = {}
    for ex in exts:
        dt = str(ex.get("document_type") or "?")
        by_type[dt] = by_type.get(dt, 0) + 1
    print("document_type 计数:", json.dumps(by_type, ensure_ascii=False, indent=2))

    for i, ex in enumerate(exts):
        fid = ex.get("file_id", "?")
        dt = ex.get("document_type", "?")
        structured = ex.get("structured") if isinstance(ex.get("structured"), dict) else {}
        stub = _is_stub(structured)
        err = structured.get("code") if structured.get("code") and structured.get("message") else None

        print(f"\n--- [{i}] file_id={fid} document_type={dt} ---")
        if err:
            print(f"  structured 为 ETL 错误包络: code={structured.get('code')}")
            continue
        print(f"  stub/占位: {stub}")
        if stub and structured.get("pov_note"):
            note = str(structured.get("pov_note"))[:200]
            print(f"  pov_note 片段: {note}...")

        keys = key_field_presence(str(dt), structured)
        if keys:
            print("  关键字段存在性:", json.dumps(keys, ensure_ascii=False))
        else:
            # 仍打印部分 keys 便于人工看
            preview = {k: structured.get(k) for k in list(structured.keys())[:12]}
            print("  structured 预览(前若干键):", json.dumps(preview, ensure_ascii=False, default=str))


def main() -> None:
    ap = argparse.ArgumentParser(description="Inspect ETL bundle from zip")
    ap.add_argument("zip_path", nargs="?", help="材料包 .zip 路径")
    ap.add_argument("--env-only", action="store_true", help="只打印环境与 OCR/VLM 解析结果")
    ap.add_argument(
        "--out",
        "-o",
        metavar="PATH",
        help="将本脚本的标准输出写入该路径（UTF-8，无 BOM）；避免 PowerShell 管道导致中文乱码",
    )
    args = ap.parse_args()

    def _run() -> int:
        print_env_report()

        if args.env_only:
            return 0

        if not args.zip_path:
            print(
                "\n未提供 zip 路径。示例:\n"
                "  python scripts/inspect_bundle_from_zip.py H:\\path\\to\\味之轩材料.zip\n"
                "  python scripts/inspect_bundle_from_zip.py H:\\path\\to\\包.zip --out reports\\inspect.txt"
            )
            return 0

        zp = Path(args.zip_path)
        if not zp.is_file():
            print(f"\n错误: 文件不存在: {zp}", file=sys.stderr)
            return 1

        inspect_zip(zp)
        return 0

    if args.out:
        out_path = Path(args.out)
        out_path.parent.mkdir(parents=True, exist_ok=True)
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            code = _run()
        out_path.write_text(buf.getvalue(), encoding="utf-8")
        print(f"已写入 UTF-8: {out_path.resolve()}", file=sys.stderr)
        raise SystemExit(code)

    raise SystemExit(_run())


if __name__ == "__main__":
    main()
