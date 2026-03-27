#!/usr/bin/env python3
"""
火山引擎「方舟」OpenAI 兼容 Chat Completions 多模态连通性测试。

官方文档（请以控制台最新为准）：
  - 对话(Chat) API: https://www.volcengine.com/docs/82379/1174746
  - 图片理解: https://www.volcengine.com/docs/82379/1362931

默认 endpoint（北京，常见为）：
  https://ark.cn-beijing.volces.com/api/v3/chat/completions

鉴权（与 OpenAI 兼容）：
  Authorization: Bearer <API Key>

环境变量（必填其一）：
  VOLCENGINE_ARK_API_KEY  或  ARK_API_KEY

可选：
  VOLCENGINE_ARK_MODEL — **必填**：方舟控制台「推理接入点」的 ID（形如 ep-xxxxxx），
    不是官网展示的模型名（如 doubao-1.5-vision-lite-250315）；未创建接入点时会 404。
  VOLCENGINE_ARK_BASE_URL — 默认 https://ark.cn-beijing.volces.com/api/v3
  （不含路径 /chat/completions，脚本会拼接）

用法（仓库根目录）：
  python scripts/test_volcengine_ark.py
  或先设置环境变量 / 使用根目录 env.volcengine（见 env.volcengine.example）
"""

from __future__ import annotations

import json
import os
import sys
from pathlib import Path

import httpx

# 16x16 白图（方舟要求单图最小边长 ≥14px，1x1 会 400）
_MIN_PNG_B64 = (
    "iVBORw0KGgoAAAANSUhEUgAAABAAAAAQCAYAAAAf8/9hAAAAFklEQVR42mP4TyFgGDVg1IBRA4aLAQBdePwurSGpXgAAAABJRU5ErkJggg=="
)


def _load_dotenv_if_present() -> None:
    root = Path(__file__).resolve().parent.parent
    for fname in (".env", "env.volcengine", "env.aliyun"):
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


def main() -> int:
    _load_dotenv_if_present()

    api_key = os.environ.get("VOLCENGINE_ARK_API_KEY") or os.environ.get("ARK_API_KEY")
    if not api_key:
        print(
            "错误：未设置 VOLCENGINE_ARK_API_KEY 或 ARK_API_KEY。",
            file=sys.stderr,
        )
        return 2

    base = (
        os.environ.get("VOLCENGINE_ARK_BASE_URL")
        or "https://ark.cn-beijing.volces.com/api/v3"
    ).rstrip("/")
    model = (os.environ.get("VOLCENGINE_ARK_MODEL") or "").strip()
    if not model:
        print(
            "错误：请设置 VOLCENGINE_ARK_MODEL 为方舟控制台「推理接入点」ID（如 ep-xxxx），"
            "不是模型展示名称。",
            file=sys.stderr,
        )
        return 2
    url = f"{base}/chat/completions"

    data_url = f"data:image/png;base64,{_MIN_PNG_B64}"
    payload = {
        "model": model,
        "temperature": 0.2,
        "max_tokens": 256,
        "messages": [
            {
                "role": "user",
                "content": [
                    {
                        "type": "text",
                        "text": "请用一句话描述这张图片里有什么（若几乎看不清也请说明）。",
                    },
                    {
                        "type": "image_url",
                        "image_url": {"url": data_url},
                    },
                ],
            },
        ],
    }
    headers = {
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json",
    }

    print(f"POST {url}")
    print(f"model={model!r}")

    try:
        with httpx.Client(timeout=httpx.Timeout(120.0)) as client:
            r = client.post(url, json=payload, headers=headers)
    except httpx.RequestError as exc:
        print(f"请求失败: {exc}", file=sys.stderr)
        return 1

    print(f"HTTP {r.status_code}")
    text = r.text
    if len(text) > 4000:
        print(text[:4000] + "\n... (truncated)")
    else:
        print(text)

    if r.status_code == 404 and "InvalidEndpointOrModel" in text:
        print(
            "\n提示：若出现 model/endpoint 不存在，请在火山方舟控制台创建对应模型的「推理接入点」，"
            "并将环境变量 VOLCENGINE_ARK_MODEL 设为该接入点 ID（ep- 开头），"
            "勿直接使用模型展示名。",
            file=sys.stderr,
        )

    if r.status_code >= 400:
        return 1

    try:
        body = r.json()
        content = body["choices"][0]["message"]["content"]
        print("\n--- 解析出的 assistant 文本 ---")
        print(content if isinstance(content, str) else json.dumps(content, ensure_ascii=False))
    except (KeyError, IndexError, TypeError, json.JSONDecodeError) as exc:
        print(f"\n(未能按 OpenAI 风格解析 choices[0].message.content: {exc})", file=sys.stderr)

    return 0 if r.status_code < 400 else 1


if __name__ == "__main__":
    raise SystemExit(main())
