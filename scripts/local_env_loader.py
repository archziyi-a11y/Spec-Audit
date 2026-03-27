"""
加载仓库根目录本地密钥文件（不提交 Git），并映射为 ETL 所需 SPECAUDIT_*。

读取顺序：`.env` → `env.aliyun` → `env.volcengine`（后者不覆盖已存在的环境变量）。

- 若存在 `ALIBABA_CLOUD_ACCESS_KEY_ID`，且未显式设置 `SPECAUDIT_ALIYUN_OCR_ENABLED`，
  则设为 `1`（启用阿里云专项 OCR）。
- 若存在 `VOLCENGINE_ARK_API_KEY` 或 `ARK_API_KEY`，则将方舟 Key/Base/接入点映射到
  `SPECAUDIT_VLM_ENABLED`、`SPECAUDIT_OPENAI_API_KEY`、`SPECAUDIT_OPENAI_BASE_URL`、
  `SPECAUDIT_VLM_MODEL`（仅当对应键尚未设置时）。

用法：在 `import specaudit` 之前调用 `load_local_env_for_etl(repo_root)`。
"""

from __future__ import annotations

import os
from pathlib import Path


def _parse_env_file(path: Path) -> None:
    if not path.is_file():
        return
    for raw in path.read_text(encoding="utf-8").splitlines():
        line = raw.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, _, val = line.partition("=")
        key, val = key.strip(), val.strip().strip('"').strip("'")
        if key and key not in os.environ:
            os.environ[key] = val


def load_local_env_for_etl(repo_root: Path) -> None:
    """从本地文件加载变量，并应用 ETL 默认映射。"""
    for fname in (".env", "env.aliyun", "env.volcengine"):
        _parse_env_file(repo_root / fname)

    if os.environ.get("ALIBABA_CLOUD_ACCESS_KEY_ID") and os.environ.get(
        "ALIBABA_CLOUD_ACCESS_KEY_SECRET"
    ):
        if not os.environ.get("SPECAUDIT_ALIYUN_OCR_ENABLED"):
            os.environ["SPECAUDIT_ALIYUN_OCR_ENABLED"] = "1"

    ark_key = os.environ.get("VOLCENGINE_ARK_API_KEY") or os.environ.get("ARK_API_KEY")
    if ark_key:
        if not os.environ.get("SPECAUDIT_VLM_ENABLED"):
            os.environ["SPECAUDIT_VLM_ENABLED"] = "1"
        if not os.environ.get("SPECAUDIT_OPENAI_API_KEY") and not os.environ.get(
            "OPENAI_API_KEY"
        ):
            os.environ["SPECAUDIT_OPENAI_API_KEY"] = ark_key
        base = (
            os.environ.get("VOLCENGINE_ARK_BASE_URL")
            or "https://ark.cn-beijing.volces.com/api/v3"
        )
        if not os.environ.get("SPECAUDIT_OPENAI_BASE_URL"):
            os.environ["SPECAUDIT_OPENAI_BASE_URL"] = base.rstrip("/")
        model = (os.environ.get("VOLCENGINE_ARK_MODEL") or "").strip()
        if model and not os.environ.get("SPECAUDIT_VLM_MODEL"):
            os.environ["SPECAUDIT_VLM_MODEL"] = model
