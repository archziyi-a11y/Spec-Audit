"""Skill 层错误载荷（与 error_envelope / error_codes 对齐）。"""

from __future__ import annotations

from typing import Any


def skill_error(
    code: str,
    message: str,
    details: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """返回 skill_error 顶层对象，与 ``specaudit.web.models.skill_error`` 形状一致。"""
    payload: dict[str, Any] = {"code": code, "message": message}
    if details:
        payload["details"] = details
    return {"skill_error": payload}
