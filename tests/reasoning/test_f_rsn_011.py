from __future__ import annotations

import json
from copy import deepcopy
from datetime import datetime, timezone
from pathlib import Path

from specaudit.reasoning import audit_from_reasoning_input
from specaudit.reasoning.models import AuditResult

FIXTURES = Path(__file__).resolve().parent / "fixtures"


def _load_fixture(name: str) -> dict:
    return json.loads((FIXTURES / name).read_text(encoding="utf-8"))


def _bundle_with_license_patch(*, uscc_missing: bool, valid_until: str | None) -> dict:
    bundle = deepcopy(_load_fixture("qualification_bundle_mizhi_zuo_pass.json"))
    for ex in bundle["extractions"]:
        if ex.get("document_type") != "business_license":
            continue
        structured = ex["structured"]
        if uscc_missing:
            structured.pop("unified_social_credit_code", None)
        else:
            structured["unified_social_credit_code"] = "91110000MA01234567"
        structured["valid_until"] = valid_until
        break
    return bundle


def test_f_rsn_011_r1_two_hard_missing_items() -> None:
    ts = datetime(2026, 3, 27, 12, 0, 0, tzinfo=timezone.utc)
    bundle = _bundle_with_license_patch(uscc_missing=True, valid_until=None)

    out = audit_from_reasoning_input(
        {
            "qualification_bundle": bundle,
            "optional_context": {
                "audit_as_of_date": "2026-03-27",
                "audit_depth": "p0_gate",
            },
        },
        checked_at=ts,
    )

    assert out["verdict"] == "fail"
    codes = [h.get("code") for h in (out.get("hard_missing") or [])]
    assert "MISSING_USCC" in codes
    assert "MISSING_VALID_UNTIL" in codes
    assert len(codes) >= 2
    AuditResult.model_validate(out)


def test_f_rsn_011_r2_only_missing_uscc_returns_single_item() -> None:
    ts = datetime(2026, 3, 27, 12, 0, 0, tzinfo=timezone.utc)
    bundle = _bundle_with_license_patch(uscc_missing=True, valid_until="2099-12-31")

    out = audit_from_reasoning_input(
        {
            "qualification_bundle": bundle,
            "optional_context": {"audit_as_of_date": "2026-03-27"},
        },
        checked_at=ts,
    )

    assert out["verdict"] == "fail"
    hard_missing = out.get("hard_missing") or []
    assert len(hard_missing) == 1
    assert hard_missing[0]["code"] == "MISSING_USCC"
    AuditResult.model_validate(out)


def test_f_rsn_011_r3_only_missing_valid_until_returns_single_item() -> None:
    ts = datetime(2026, 3, 27, 12, 0, 0, tzinfo=timezone.utc)
    bundle = _bundle_with_license_patch(uscc_missing=False, valid_until=None)

    out = audit_from_reasoning_input(
        {
            "qualification_bundle": bundle,
            "optional_context": {"audit_as_of_date": "2026-03-27"},
        },
        checked_at=ts,
    )

    assert out["verdict"] == "fail"
    hard_missing = out.get("hard_missing") or []
    assert len(hard_missing) == 1
    assert hard_missing[0]["code"] == "MISSING_VALID_UNTIL"
    AuditResult.model_validate(out)


def test_f_rsn_011_r4_p1_full_expired_is_error() -> None:
    ts = datetime(2026, 3, 27, 12, 0, 0, tzinfo=timezone.utc)
    bundle = _bundle_with_license_patch(uscc_missing=False, valid_until="2026-01-01")

    out = audit_from_reasoning_input(
        {
            "qualification_bundle": bundle,
            "optional_context": {
                "audit_as_of_date": "2026-03-27",
                "audit_depth": "p1_full",
            },
        },
        checked_at=ts,
    )

    g2 = [
        v
        for v in (out.get("rule_violations") or [])
        if v.get("rule_id") == "PLAN-3.2-G2"
    ]
    assert len(g2) == 1
    assert g2[0]["severity"] == "error"
    AuditResult.model_validate(out)


def test_f_rsn_011_r5_p0_gate_expired_is_warning() -> None:
    ts = datetime(2026, 3, 27, 12, 0, 0, tzinfo=timezone.utc)
    bundle = _bundle_with_license_patch(uscc_missing=False, valid_until="2026-01-01")

    out = audit_from_reasoning_input(
        {
            "qualification_bundle": bundle,
            "optional_context": {
                "audit_as_of_date": "2026-03-27",
                "audit_depth": "p0_gate",
            },
        },
        checked_at=ts,
    )

    g2 = [
        v
        for v in (out.get("rule_violations") or [])
        if v.get("rule_id") == "PLAN-3.2-G2"
    ]
    assert len(g2) == 1
    assert g2[0]["severity"] == "warning"
    AuditResult.model_validate(out)
