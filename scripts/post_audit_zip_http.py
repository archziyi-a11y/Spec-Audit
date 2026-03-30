#!/usr/bin/env python3
"""
对运行中的 serve_web 发起 multipart POST /v1/audit/qualifications。

用法（仓库根，服务已监听）:
  python scripts/post_audit_zip_http.py path/to/包.zip --base-url http://127.0.0.1:8000
  python scripts/post_audit_zip_http.py path/to/包.zip --out reports/step4-response.json
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import httpx


def main() -> None:
    parser = argparse.ArgumentParser(description="POST zip to /v1/audit/qualifications")
    parser.add_argument("zip_path", type=Path)
    parser.add_argument("--base-url", default="http://127.0.0.1:8000")
    parser.add_argument("--timeout", type=float, default=1800.0)
    parser.add_argument("--out", type=Path, help="写入完整响应 JSON（UTF-8）")
    args = parser.parse_args()

    zp = args.zip_path
    if not zp.is_file():
        print(f"错误: 不是文件: {zp}", file=sys.stderr)
        sys.exit(1)

    url = f"{args.base_url.rstrip('/')}/v1/audit/qualifications"
    data = zp.read_bytes()
    files = {"archive": (zp.name, data, "application/zip")}
    r = httpx.post(url, files=files, timeout=args.timeout)

    try:
        body = r.json()
    except json.JSONDecodeError:
        print(f"错误: 响应非 JSON，HTTP {r.status_code}", file=sys.stderr)
        print(r.text[:2000], file=sys.stderr)
        sys.exit(1)

    summary: dict = {
        "http_status": r.status_code,
        "zip": str(zp.resolve()),
    }
    if r.status_code != 200:
        summary["body"] = body
    elif isinstance(body, dict) and "skill_error" in body:
        summary["skill_error"] = body["skill_error"]
    elif isinstance(body, dict) and "audit_result" in body:
        ar = body["audit_result"]
        violations = ar.get("rule_violations") or []
        summary["audit_id"] = str(ar.get("audit_id"))
        summary["verdict"] = ar.get("verdict")
        summary["hard_missing"] = ar.get("hard_missing")
        summary["rule_violation_rule_ids"] = [
            x.get("rule_id") for x in violations if isinstance(x, dict)
        ]
        summary["rule_violations_count"] = len(violations)
    else:
        summary["unexpected_body_keys"] = list(body.keys()) if isinstance(body, dict) else None

    print(json.dumps(summary, ensure_ascii=False, indent=2))
    if args.out:
        args.out.parent.mkdir(parents=True, exist_ok=True)
        args.out.write_text(json.dumps(body, ensure_ascii=False, indent=2), encoding="utf-8")
        print(f"已写入: {args.out.resolve()}", file=sys.stderr)

    if r.status_code != 200:
        sys.exit(1)
    if isinstance(body, dict) and "skill_error" in body:
        sys.exit(2)


if __name__ == "__main__":
    main()
