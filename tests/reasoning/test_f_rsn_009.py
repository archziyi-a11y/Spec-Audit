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


def test_f_rsn_009_id_card_split_faces_for_same_person_passes() -> None:
    bundle = deepcopy(_load_fixture("qualification_bundle_mizhi_zuo_pass.json"))
    ts = datetime(2026, 3, 25, 12, 0, 0, tzinfo=timezone.utc)

    for idx, ex in enumerate(bundle["extractions"]):
        if ex.get("document_type") != "id_card":
            continue
        if idx == 1:
            ex["structured"] = {
                "holder_name": "张三",
                "id_number": "110101199001010011",
                "has_front": True,
                "has_back": False,
                "id_valid_until": "2099-12-31",
            }
            bundle["extractions"].append(
                {
                    "file_id": "id_1_back",
                    "document_type": "id_card",
                    "structured": {
                        "holder_name": "张三",
                        "id_number": "110101199001010011",
                        "has_front": False,
                        "has_back": True,
                        "id_valid_until": "2099-12-31",
                    },
                }
            )
            break

    out = audit_from_reasoning_input(
        {
            "qualification_bundle": bundle,
            "optional_context": {"audit_as_of_date": "2026-03-25"},
        },
        checked_at=ts,
    )
    assert out["verdict"] == "pass"
    assert out.get("rule_violations") is None
    AuditResult.model_validate(out)


def test_f_rsn_009_split_faces_across_people_still_fails() -> None:
    bundle = deepcopy(_load_fixture("qualification_bundle_mizhi_zuo_pass.json"))
    ts = datetime(2026, 3, 25, 12, 0, 0, tzinfo=timezone.utc)

    for ex in bundle["extractions"]:
        if ex.get("document_type") != "id_card":
            continue
        ex["structured"] = {
            "holder_name": "张三",
            "id_number": "110101199001010011",
            "has_front": True,
            "has_back": False,
            "id_valid_until": "2099-12-31",
        }
        break

    bundle["extractions"].append(
        {
            "file_id": "id_other_back",
            "document_type": "id_card",
            "structured": {
                "holder_name": "李四",
                "id_number": "110101199202020022",
                "has_front": False,
                "has_back": True,
                "id_valid_until": "2099-12-31",
            },
        }
    )

    out = audit_from_reasoning_input(
        {
            "qualification_bundle": bundle,
            "optional_context": {"audit_as_of_date": "2026-03-25"},
        },
        checked_at=ts,
    )
    assert out["verdict"] == "fail"
    rules = out.get("rule_violations") or []
    assert any(v.get("rule_id") == "PLAN-3.2.1-1.1" for v in rules)
    AuditResult.model_validate(out)
