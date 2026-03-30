"""Pydantic 模型：与 contract_docs 中 reasoning_input / audit_result 等契约对齐。"""

from __future__ import annotations

import re
from datetime import date, datetime, timezone
from typing import Annotated, Any, Literal, Union
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, field_validator

FourFlowsStrictness = Literal["strict", "lenient", "observe"]

# --- business_license_schema.json ---


class BusinessLicense(BaseModel):
    model_config = ConfigDict(extra="forbid")

    document_type: Literal["business_license", "unknown"]
    unified_social_credit_code: str | None = None
    legal_name: str | None = None
    legal_representative: str | None = None
    registered_capital: str | None = None
    establishment_date: str | None = None
    business_address: str | None = None
    business_scope: str | None = None
    valid_until: str | None = None
    raw_fields: dict[str, str] | None = None
    extraction_confidence: Annotated[float, Field(ge=0.0, le=1.0)]
    warnings: list[str] | None = None

    @field_validator("unified_social_credit_code")
    @classmethod
    def uscc_pattern(cls, v: str | None) -> str | None:
        if v is None:
            return v
        if not re.match(
            r"^[0-9A-HJ-NPQRTUWXY]{2}\d{6}[0-9A-HJ-NPQRTUWXY]{10}$",
            v,
        ):
            raise ValueError("unified_social_credit_code format invalid")
        return v


# --- optional_context_schema.json ---


class OptionalContext(BaseModel):
    model_config = ConfigDict(extra="forbid")

    audit_as_of_date: date | None = None
    channel: str | None = None
    audit_depth: Literal["p0_gate", "p1_full"] | None = None
    four_flows_strictness: FourFlowsStrictness | None = None
    enable_package_coverage: bool | None = None
    coverage_profile: Literal["p0_screening", "p1_gold"] | None = None
    coverage_signal: dict[str, Any] | None = None
    short_circuit_on_p0_hard_missing: bool | None = None
    visual_classifier_mode: Literal["fill_missing", "override"] | None = None
    visual_classifier_min_confidence: float | None = Field(default=None, ge=0.0, le=1.0)


# --- error_envelope.schema.json ---


class ErrorEnvelope(BaseModel):
    model_config = ConfigDict(extra="forbid")

    code: str
    message: str
    details: dict[str, Any] | None = None


# --- qualification_bundle.schema.json（F-RSN-001 最小校验，bundle 路径 stub） ---


class QualificationBundle(BaseModel):
    model_config = ConfigDict(extra="forbid")

    submission_id: str
    extractions: list[dict[str, Any]] = Field(default_factory=list)


# --- reasoning_input 三分支 ---


class ReasoningInputStructuredLicense(BaseModel):
    model_config = ConfigDict(extra="forbid")

    structured_license: BusinessLicense
    optional_context: OptionalContext | None = None


class ReasoningInputEtlError(BaseModel):
    model_config = ConfigDict(extra="forbid")

    etl_error: ErrorEnvelope
    optional_context: OptionalContext | None = None


class ReasoningInputQualificationBundle(BaseModel):
    model_config = ConfigDict(extra="forbid")

    qualification_bundle: QualificationBundle
    optional_context: OptionalContext | None = None


ReasoningInput = Union[
    ReasoningInputQualificationBundle,
    ReasoningInputStructuredLicense,
    ReasoningInputEtlError,
]


# --- audit_result_schema.json ---


class HardMissingItem(BaseModel):
    model_config = ConfigDict(extra="forbid")

    code: str
    message: str
    field: str | None = None
    details: dict[str, Any] | None = None


class RuleViolation(BaseModel):
    model_config = ConfigDict(extra="forbid")

    rule_id: Annotated[
        str,
        Field(
            pattern=r"^(PLAN-|RSN-)",
            description="须匹配 audit_result_schema：PLAN-* 或 RSN-*",
        ),
    ]
    message: str
    severity: Literal["error", "warning", "info"] | None = None


class AuditResult(BaseModel):
    model_config = ConfigDict(extra="forbid")

    audit_id: UUID
    verdict: Literal["pass", "fail", "needs_manual_review"]
    checked_at: datetime
    hard_missing: list[HardMissingItem] | None = None
    rule_violations: list[RuleViolation] | None = None
    evidence_refs: list[str] | None = None
    summary_for_operator: str | None = None


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


def audit_as_of_from_context(
    optional_context: OptionalContext | None,
    checked_at: datetime,
) -> date:
    """未提供 audit_as_of_date 时使用 checked_at 的 UTC 日历日（D-POV-003 口径）。"""
    if optional_context and optional_context.audit_as_of_date is not None:
        return optional_context.audit_as_of_date
    return checked_at.astimezone(timezone.utc).date()
