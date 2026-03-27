"""F-SKL-001：``audit_agent_qualifications`` 与 HTTP JSON 路径同源编排。"""

from __future__ import annotations

from specaudit.openclaw_skill import audit_agent_qualifications, skill_error


def test_audit_agent_qualifications_inline_returns_audit_result() -> None:
    out = audit_agent_qualifications(
        documents=[{"kind": "image", "payload_ref": "inline://demo-license-image"}],
        locale="zh-CN",
    )
    assert "skill_error" not in out
    assert "audit_result" in out
    ar = out["audit_result"]
    assert ar.get("verdict") in {"pass", "fail", "needs_manual_review"}


def test_audit_agent_qualifications_invalid_request_skill_error() -> None:
    out = audit_agent_qualifications(documents=[])
    assert "audit_result" not in out
    assert out["skill_error"]["code"] == "SKL_INVALID_REQUEST"


def test_audit_agent_qualifications_mutually_exclusive() -> None:
    out = audit_agent_qualifications(
        documents=[{"kind": "image", "payload_ref": "inline://x"}],
    )
    keys = set(out.keys())
    assert keys == {"audit_result"} or keys == {"skill_error"}


def test_skill_error_helper_contract() -> None:
    e = skill_error("SKL_INVALID_REQUEST", "bad", {"x": 1})
    assert set(e.keys()) == {"skill_error"}
