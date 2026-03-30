#!/usr/bin/env python3
"""
F-ETL-013 M0：从 zip 跑 ETL，输出可归档 JSON。

字段含 document_type 计数、unknown、ETL 错误码列表、zip_path_hints。
与 inspect_bundle_from_zip 同本地 env；`--rule-only` 在加载后关闭通用 OCR 与视觉路由，
Route 主要依赖路径 document_type_hint 与 no_hint_fallback（不要求与真机 VLM 一致）。

用法:
  python scripts/m0_baseline_bundle_report.py <zip> --json-out out.json
  python scripts/m0_baseline_bundle_report.py <zip> --rule-only --json-out out.json

交叉对照见 workspace/data/routing-baseline/RUNBOOK.md。
"""

from __future__ import annotations

import argparse
import json
import os
import sys
from datetime import datetime, timezone
from pathlib import Path
from tempfile import TemporaryDirectory

_REPO_ROOT = Path(__file__).resolve().parents[1]
if str(_REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(_REPO_ROOT))

import importlib.util  # noqa: E402

_loader_spec = importlib.util.spec_from_file_location(
    "local_env_loader",
    _REPO_ROOT / "scripts" / "local_env_loader.py",
)
assert _loader_spec and _loader_spec.loader
_local_env = importlib.util.module_from_spec(_loader_spec)
_loader_spec.loader.exec_module(_local_env)
_local_env.load_local_env_for_etl(_REPO_ROOT)


def _apply_rule_only_env() -> None:
    os.environ["SPECAUDIT_ALIYUN_OCR_ENABLED"] = "0"
    os.environ["SPECAUDIT_VISUAL_ROUTING_ENABLED"] = "0"
    os.environ["SPECAUDIT_CLASSIFIER_ENABLED"] = "0"


def main() -> None:
    ap = argparse.ArgumentParser(description="M0 baseline bundle JSON report from zip")
    ap.add_argument("zip_path", help="材料包 .zip 路径")
    ap.add_argument(
        "--rule-only",
        action="store_true",
        help="加载本地 env 后强制关闭阿里云 OCR 与视觉路由（仅路径 hint + fallback）",
    )
    ap.add_argument(
        "--json-out",
        type=Path,
        help="写入完整 JSON 报告的路径（父目录须已存在或可创建）",
    )
    args = ap.parse_args()

    if args.rule_only:
        _apply_rule_only_env()

    from specaudit.etl.cloud_ocr import reset_cloud_ocr_cache  # noqa: E402
    from specaudit.etl.vlm_factory import reset_vlm_extractor_cache  # noqa: E402

    reset_cloud_ocr_cache()
    reset_vlm_extractor_cache()

    from specaudit.etl import extract_qualification_bundle  # noqa: E402
    from specaudit.web.zip_import import unpack_zip_to_submission  # noqa: E402

    zp = Path(args.zip_path)
    if not zp.is_file():
        print(f"错误: 文件不存在: {zp}", file=sys.stderr)
        sys.exit(1)

    data = zp.read_bytes()
    with TemporaryDirectory(prefix="specaudit-m0-") as td:
        root = Path(td)
        submission, resolver = unpack_zip_to_submission(data, root)
        bundle = extract_qualification_bundle(submission, resolve_payload=resolver)
        submission_id = submission.get("submission_id")
        files_snapshot = list(submission.get("files") or [])

    # document_type_hint：zip 路径规则产出，可为空
    file_hints: list[dict[str, str | None]] = [
        {
            "payload_ref": str(f.get("payload_ref") or ""),
            "document_type_hint": f.get("document_type_hint"),
        }
        for f in files_snapshot
    ]

    exts = bundle.get("extractions") or []
    by_type: dict[str, int] = {}
    unknown_payload_refs: list[str] = []
    etl_errors: list[dict[str, str | None]] = []

    for ex in exts:
        dt = str(ex.get("document_type") or "unknown")
        by_type[dt] = by_type.get(dt, 0) + 1
        raw_s = ex.get("structured")
        structured = raw_s if isinstance(raw_s, dict) else {}
        if dt == "unknown":
            ref = None
            for f in files_snapshot:
                if f.get("file_id") == ex.get("file_id"):
                    ref = f.get("payload_ref")
                    break
            if ref:
                unknown_payload_refs.append(str(ref))
        if structured.get("code") and structured.get("message"):
            etl_errors.append(
                {
                    "file_id": str(ex.get("file_id", "")),
                    "code": str(structured.get("code", "")),
                    "message": str(structured.get("message", ""))[:500],
                }
            )

    codes = sorted({e["code"] or "" for e in etl_errors if e.get("code")})

    report = {
        "schema": "specaudit.m0_baseline_bundle_report.v1",
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "zip_path": str(zp.resolve()),
        "rule_only_env": bool(args.rule_only),
        "submission_id": submission_id,
        "extraction_count": len(exts),
        "zip_path_hints": file_hints,
        "document_type_counts": dict(sorted(by_type.items())),
        "unknown_count": by_type.get("unknown", 0),
        "unknown_payload_refs_sample": unknown_payload_refs[:50],
        "etl_error_codes": codes,
        "etl_errors": etl_errors[:200],
    }

    text = json.dumps(report, ensure_ascii=False, indent=2)
    print(text)

    if args.json_out:
        args.json_out.parent.mkdir(parents=True, exist_ok=True)
        args.json_out.write_text(text + "\n", encoding="utf-8")
        print(f"\n(wrote {args.json_out})", file=sys.stderr)


if __name__ == "__main__":
    main()
