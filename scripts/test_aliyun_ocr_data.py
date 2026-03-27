#!/usr/bin/env python3
"""
从 workspace/data 资料包中选取典型图片，调用阿里云 OCR：
营业执照、身份证；若有不动产权证路径再测第三项。

依赖：与 scripts/test_aliyun_ocr.py 相同（alibabacloud-ocr-api20210707 等）。
密钥：仓库根目录 `.env` 或 `env.aliyun`。

用法：
  python scripts/test_aliyun_ocr_data.py
  python scripts/test_aliyun_ocr_data.py --root H:\\path\\to\\data
"""

from __future__ import annotations

import argparse
import os
import sys
from io import BytesIO
from pathlib import Path
from typing import Any


def _load_env_files() -> None:
    root = Path(__file__).resolve().parent.parent
    for fname in (".env", "env.aliyun"):
        env_path = root / fname
        if not env_path.is_file():
            continue
        for raw in env_path.read_text(encoding="utf-8").splitlines():
            line = raw.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            key, _, val = line.partition("=")
            key, val = key.strip(), val.strip().strip('"').strip("'")
            if key and key not in os.environ:
                os.environ[key] = val


def _iter_images(root: Path) -> list[Path]:
    out: list[Path] = []
    for p in root.rglob("*"):
        if not p.is_file():
            continue
        if p.suffix.lower() not in (".png", ".jpg", ".jpeg", ".bmp", ".webp"):
            continue
        out.append(p)
    return sorted(out)


def _pick_business_license(images: list[Path]) -> Path | None:
    for p in images:
        if "营业执照" in p.name:
            return p
    for p in images:
        if "营业执照" in str(p):
            return p
    return None


def _pick_idcard(images: list[Path]) -> Path | None:
    for p in images:
        if "身份证" in p.name and "港澳台" not in p.name:
            return p
    for p in images:
        if "身份证" in str(p) and "港澳台" not in str(p):
            return p
    return None


def _pick_estate(images: list[Path]) -> Path | None:
    for p in images:
        s = str(p)
        if "产权" in s or "不动产" in s:
            return p
    return None


def _summarize(title: str, resp: Any) -> None:
    body = resp.body
    print(f"\n--- {title} ---")
    if body is None:
        print("(empty body)")
        return
    print(f"HTTP {resp.status_code}  RequestId={body.request_id}")
    if body.code:
        print(f"Code={body.code}  Message={body.message}")
    if body.data:
        s = body.data if isinstance(body.data, str) else str(body.data)
        print(f"Data (前 500 字): {s[:500]}...")


def main() -> int:
    _load_env_files()
    ak = os.environ.get("ALIBABA_CLOUD_ACCESS_KEY_ID")
    sk = os.environ.get("ALIBABA_CLOUD_ACCESS_KEY_SECRET")
    if not ak or not sk:
        print(
            "缺少 ALIBABA_CLOUD_ACCESS_KEY_ID / SECRET；请配置 .env 或 env.aliyun",
            file=sys.stderr,
        )
        return 2

    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--root",
        type=Path,
        default=Path(__file__).resolve().parent.parent / "workspace" / "data",
        help="资料包根目录（默认 workspace/data）",
    )
    args = parser.parse_args()
    data_root: Path = args.root
    if not data_root.is_dir():
        print(f"目录不存在: {data_root}", file=sys.stderr)
        return 2

    images = _iter_images(data_root)
    if not images:
        print(f"未在 {data_root} 下找到 png/jpg/jpeg 图片。", file=sys.stderr)
        return 2

    bl = _pick_business_license(images)
    ic = _pick_idcard(images)
    es = _pick_estate(images)

    print(f"扫描到图片 {len(images)} 张")
    print(f"选用 营业执照: {bl or '(未匹配到文件名/路径含「营业执照」)'}")
    print(f"选用 身份证:   {ic or '(未匹配)'}")
    print(f"选用 不动产权: {es or '(未匹配，跳过)'}")

    from alibabacloud_ocr_api20210707.client import Client
    from alibabacloud_ocr_api20210707.models import (
        RecognizeBusinessLicenseRequest,
        RecognizeEstateCertificationRequest,
        RecognizeIdcardRequest,
    )
    from alibabacloud_tea_openapi.models import Config
    from alibabacloud_tea_util.models import RuntimeOptions

    endpoint = os.environ.get(
        "ALIBABA_CLOUD_OCR_ENDPOINT", "ocr-api.cn-hangzhou.aliyuncs.com"
    )
    client = Client(
        Config(
            access_key_id=ak,
            access_key_secret=sk,
            endpoint=endpoint,
        )
    )
    runtime = RuntimeOptions()

    def call_body(label: str, path: Path, fn: Any) -> None:
        raw = path.read_bytes()
        bio = BytesIO(raw)
        try:
            resp = fn(bio)
            _summarize(f"{label}  ← {path.name}", resp)
        except Exception as exc:  # noqa: BLE001
            print(f"\n--- {label} ({path.name}) ---\nERROR: {exc}")

    if bl:
        call_body(
            "RecognizeBusinessLicense",
            bl,
            lambda bio: client.recognize_business_license_with_options(
                RecognizeBusinessLicenseRequest(body=bio),
                runtime,
            ),
        )
    else:
        print("\n(跳过营业执照：未找到合适图片)")

    if ic:
        call_body(
            "RecognizeIdcard",
            ic,
            lambda bio: client.recognize_idcard_with_options(
                RecognizeIdcardRequest(
                    body=bio,
                    output_figure=False,
                    output_quality_info=False,
                ),
                runtime,
            ),
        )
    else:
        print("\n(跳过身份证：未找到合适图片)")

    if es:
        call_body(
            "RecognizeEstateCertification",
            es,
            lambda bio: client.recognize_estate_certification_with_options(
                RecognizeEstateCertificationRequest(body=bio),
                runtime,
            ),
        )

    print("\n完成。")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
