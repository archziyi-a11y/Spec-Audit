"""ETL 失败路径：构造符合 error_envelope.schema.json 的字典。"""

from __future__ import annotations

from typing import Any


def build_error_envelope(
    code: str,
    message: str,
    details: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """返回 {code, message, details?}。

    与 contract_docs/error_envelope.schema.json 对齐。
    """
    env: dict[str, Any] = {"code": code, "message": message}
    if details:
        env["details"] = details
    return env
