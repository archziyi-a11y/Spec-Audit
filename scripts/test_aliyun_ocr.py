#!/usr/bin/env python3
"""
调用阿里云文字识别 ocr-api (2021-07-07) 的三个接口做连通性验证：

- RecognizeBusinessLicense — 营业执照
- RecognizeIdcard — 身份证
- RecognizeEstateCertification — 不动产权证

官方文档见仓库内 docs/api/ALIYUN_OCR.zh-CN.md

环境变量（必填）：
  ALIBABA_CLOUD_ACCESS_KEY_ID
  ALIBABA_CLOUD_ACCESS_KEY_SECRET

可选：
  ALIBABA_CLOUD_OCR_ENDPOINT — 默认 ocr-api.cn-hangzhou.aliyuncs.com
  ALIBABA_ESTATE_TEST_URL — 不动产权证测试图公网 URL（须为真实不动产权证版式，否则接口返回 unmatchedImageType）

说明：
  使用官方文档中的示例图片 Url 可验证 AK 与「营业执照 / 身份证」开通情况。
  本地 body 二进制上传若遇 SDK 报 image content is missing，可优先使用 Url 或升级 SDK，
  详见 ALIYUN_OCR.zh-CN.md。

用法：
  pip install alibabacloud-ocr-api20210707 alibabacloud-tea-openapi alibabacloud-tea-util
  在仓库根目录使用 `.env` 或 `env.aliyun`（与 env.aliyun.example 同格式）填写 Key，
  或设置环境变量后：python scripts/test_aliyun_ocr.py
"""

from __future__ import annotations

import os
import sys
from pathlib import Path
from typing import Any


def _load_dotenv_if_present() -> None:
    """加载仓库根目录 `.env` 与/或 `env.aliyun`（KEY=VALUE，不依赖 python-dotenv）。

    先读 `.env` 再读 `env.aliyun`；已存在于操作系统环境变量中的键不会被覆盖。
    """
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

# 阿里云文档中的示例图（营业执照 PNG）
SAMPLE_BUSINESS_LICENSE_URL = (
    "https://img.alicdn.com/tfs/TB1nnHJNSrqK1RjSZK9XXXyypXa-564-829.png"
)
# 身份证示例（文档中的 Url）
SAMPLE_IDCARD_URL = (
    "https://img.alicdn.com/tfs/TB1q5IeXAvoK1RjSZFNXXcxMVXa-483-307.jpg"
)


def _summarize_response(name: str, resp: Any) -> None:
    body = resp.body
    if body is None:
        print(f"\n=== {name} ===\n(empty body)")
        return
    print(f"\n=== {name} ===")
    print(f"HTTP status_code: {resp.status_code}")
    print(f"RequestId: {body.request_id}")
    if body.code:
        print(f"Code: {body.code}")
    if body.message:
        print(f"Message: {body.message}")
    if body.data:
        s = body.data if isinstance(body.data, str) else str(body.data)
        preview = s[:400] + ("..." if len(s) > 400 else "")
        print(f"Data (preview): {preview}")


def _call_safe(label: str, fn: Any) -> None:
    try:
        resp = fn()
        _summarize_response(label, resp)
    except Exception as exc:  # noqa: BLE001
        print(f"\n=== {label} ===\nERROR: {type(exc).__name__}: {exc}")


def main() -> int:
    _load_dotenv_if_present()
    ak = os.environ.get("ALIBABA_CLOUD_ACCESS_KEY_ID")
    sk = os.environ.get("ALIBABA_CLOUD_ACCESS_KEY_SECRET")
    if not ak or not sk:
        print(
            "请设置环境变量 ALIBABA_CLOUD_ACCESS_KEY_ID 与 "
            "ALIBABA_CLOUD_ACCESS_KEY_SECRET 后再运行。",
            file=sys.stderr,
        )
        return 2

    endpoint = os.environ.get(
        "ALIBABA_CLOUD_OCR_ENDPOINT", "ocr-api.cn-hangzhou.aliyuncs.com"
    )

    from alibabacloud_ocr_api20210707.client import Client
    from alibabacloud_ocr_api20210707.models import (
        RecognizeBusinessLicenseRequest,
        RecognizeEstateCertificationRequest,
        RecognizeIdcardRequest,
    )
    from alibabacloud_tea_openapi.models import Config
    from alibabacloud_tea_util.models import RuntimeOptions

    config = Config(
        access_key_id=ak,
        access_key_secret=sk,
        endpoint=endpoint,
    )
    client = Client(config)
    runtime = RuntimeOptions()

    _call_safe(
        "RecognizeBusinessLicense (示例营业执照图)",
        lambda: client.recognize_business_license_with_options(
            RecognizeBusinessLicenseRequest(url=SAMPLE_BUSINESS_LICENSE_URL),
            runtime,
        ),
    )

    _call_safe(
        "RecognizeIdcard (示例身份证图)",
        lambda: client.recognize_idcard_with_options(
            RecognizeIdcardRequest(url=SAMPLE_IDCARD_URL),
            runtime,
        ),
    )

    estate_url = os.environ.get("ALIBABA_ESTATE_TEST_URL", "").strip()
    if estate_url:
        _call_safe(
            "RecognizeEstateCertification (自定义不动产权证图 URL)",
            lambda: client.recognize_estate_certification_with_options(
                RecognizeEstateCertificationRequest(url=estate_url),
                runtime,
            ),
        )
    else:
        print(
            "\n=== RecognizeEstateCertification (跳过) ===\n"
            "未设置 ALIBABA_ESTATE_TEST_URL。请提供公网可访问的**不动产权证**图片 URL 再测；"
            "勿使用营业执照示例图，否则会返回 unmatchedImageType。"
        )

    print(
        "\n完成。若出现 noPermission / 欠费，请检查 RAM 策略与 OCR 产品开通及资源包。"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
