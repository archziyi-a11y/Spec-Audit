"""qualification_bundle 分支：按 rule_catalog /《计划书》§3.2.1 分层校验。

structured 字段约定（ETL 未专项 schema 前由本模块与契约测试共同约束）：

- id_card: has_front, has_back, id_valid_until
- lease_contract: lessee_name, valid_until
- property_rights: owner_name, valid_until
- transaction_chain_document: chain_index(1|2),
  contract/invoice/payment/logistics_present
- financial_statement: statement_kind, period_bucket, entity_name
- tax_*: period_bucket；system_subaccount_evidence: access_path_present

rule_id 真源：workspace/contract_docs/rule_catalog.yaml。
"""

from __future__ import annotations

import re
import unicodedata
from datetime import date, datetime
from typing import Any, Literal
from uuid import UUID

from pydantic import ValidationError

from specaudit.reasoning.license_rules import audit_structured_license, validity_status
from specaudit.reasoning.models import (
    AuditResult,
    BusinessLicense,
    HardMissingItem,
    OptionalContext,
    QualificationBundle,
    RuleViolation,
    audit_as_of_from_context,
)

Verdict = Literal["pass", "fail", "needs_manual_review"]


def normalize_subject_name(s: str | None) -> str:
    """D-POV-003：Unicode NFC + trim + 连续空白折叠。"""
    if s is None:
        return ""
    t = unicodedata.normalize("NFC", str(s).strip())
    return re.sub(r"\s+", " ", t)


def _parse_bool(d: dict[str, Any], key: str, default: bool = False) -> bool:
    v = d.get(key)
    if isinstance(v, bool):
        return v
    return default


def _primary_business_license(exts: list[dict[str, Any]]) -> BusinessLicense | None:
    for ex in exts:
        if ex.get("document_type") != "business_license":
            continue
        structured = ex.get("structured") or {}
        try:
            return BusinessLicense.model_validate(structured)
        except ValidationError:
            continue
    return None


def _four_flows_mode(ctx: OptionalContext | None) -> str:
    if ctx and ctx.four_flows_strictness:
        return ctx.four_flows_strictness
    return "strict"


def _check_id_cards(
    exts: list[dict[str, Any]],
    as_of: date,
    out: list[RuleViolation],
) -> None:
    """PLAN-3.2.1-1.1 / PLAN-3.2-G1：法人/实控人身份证正反面与有效期。"""
    id_rows = [e for e in exts if e.get("document_type") == "id_card"]
    if not id_rows:
        out.append(
            RuleViolation(
                rule_id="PLAN-3.2.1-1.1",
                message="未提供身份证（id_card）材料或未识别为身份证类型。",
                severity="error",
            )
        )
        return

    ok_set = False
    for ex in id_rows:
        s = ex.get("structured") or {}
        front = _parse_bool(s, "has_front")
        back = _parse_bool(s, "has_back")
        if front and back:
            ok_set = True
        vu = s.get("id_valid_until")
        if isinstance(vu, str) and vu.strip():
            st, _ = validity_status(vu, as_of=as_of)
            if st == "expired":
                out.append(
                    RuleViolation(
                        rule_id="PLAN-3.2-G1",
                        message="身份证已超过有效期（相对审核基准日）。",
                        severity="error",
                    )
                )
            elif st == "unparsed":
                out.append(
                    RuleViolation(
                        rule_id="PLAN-3.2-G1",
                        message=f"身份证有效期无法解析：{vu!r}。",
                        severity="warning",
                    )
                )
            elif st == "invalid":
                out.append(
                    RuleViolation(
                        rule_id="PLAN-3.2-G1",
                        message="身份证缺少可解析的有效期信息。",
                        severity="warning",
                    )
                )

    if not ok_set:
        out.append(
            RuleViolation(
                rule_id="PLAN-3.2.1-1.1",
                message="身份证须含正反面（同人一套即可）；当前未同时识别正反面。",
                severity="error",
            )
        )


def _check_site_material(
    exts: list[dict[str, Any]],
    legal_name: str,
    as_of: date,
    out: list[RuleViolation],
) -> None:
    """PLAN-3.2.1-2.2 / PLAN-3.2-G3 / PLAN-3.2-G4：经营场所租赁或产权。"""
    leases = [e for e in exts if e.get("document_type") == "lease_contract"]
    props = [e for e in exts if e.get("document_type") == "property_rights"]
    if not leases and not props:
        out.append(
            RuleViolation(
                rule_id="PLAN-3.2.1-2.2",
                message="缺少实际经营场所的租赁合同或产权证明类材料。",
                severity="error",
            )
        )
        return

    def _lease_ok(ex: dict[str, Any]) -> bool:
        s = ex.get("structured") or {}
        lessee = normalize_subject_name(s.get("lessee_name"))
        ln = normalize_subject_name(legal_name)
        if lessee and ln and lessee != ln:
            return False
        vu = s.get("valid_until")
        if not isinstance(vu, str) or not vu.strip():
            return False
        st, _ = validity_status(vu, as_of=as_of)
        return st == "ok"

    def _prop_ok(ex: dict[str, Any]) -> bool:
        s = ex.get("structured") or {}
        owner = normalize_subject_name(s.get("owner_name"))
        ln = normalize_subject_name(legal_name)
        if owner and ln and owner != ln:
            return False
        vu = s.get("valid_until")
        if not isinstance(vu, str) or not vu.strip():
            return True  # §3.4 产权可无明确有效期 — 有材料即部分满足
        st, _ = validity_status(vu, as_of=as_of)
        return st in ("ok", "unparsed")

    lease_ok = any(_lease_ok(e) for e in leases)
    prop_ok = any(_prop_ok(e) for e in props)
    if lease_ok or prop_ok:
        return

    # 优先按实际存在的文档类型回填对应 rule_id，避免 PLAN-3.2-G3 与 PLAN-3.2-G4 混用。
    if leases and not lease_ok:
        out.append(
            RuleViolation(
                rule_id="PLAN-3.2.1-2.2",
                message="实际经营场所材料不满足要求：租赁合同承租人/有效期与营业执照主体不一致或不满足要求。",
                severity="error",
            )
        )
    if props and not prop_ok:
        out.append(
            RuleViolation(
                rule_id="PLAN-3.2.1-2.2",
                message="实际经营场所材料不满足要求：产权证明归属/有效期与营业执照主体不一致或不满足要求。",
                severity="error",
            )
        )


def _check_transaction_chains(
    exts: list[dict[str, Any]],
    mode: str,
    out: list[RuleViolation],
) -> None:
    """PLAN-3.2.1-3.1：两套业务链 + 四流合一（可配置严格度）。"""
    txs = [e for e in exts if e.get("document_type") == "transaction_chain_document"]
    by_chain: dict[int, list[dict[str, Any]]] = {1: [], 2: []}
    for ex in txs:
        s = ex.get("structured") or {}
        idx = s.get("chain_index")
        if isinstance(idx, int) and idx in (1, 2):
            by_chain[idx].append(s)
        elif isinstance(idx, str) and idx.isdigit():
            ii = int(idx)
            if ii in (1, 2):
                by_chain[ii].append(s)

    for c in (1, 2):
        if not by_chain[c]:
            out.append(
                RuleViolation(
                    rule_id="PLAN-3.2.1-3.1",
                    message=(
                        f"业务链 {c} 缺少交易链材料（transaction_chain_document）。"
                    ),
                    severity="error",
                )
            )
            continue

        merged: dict[str, bool] = {}
        for s in by_chain[c]:
            for k in (
                "contract_present",
                "invoice_present",
                "payment_present",
                "logistics_present",
            ):
                merged[k] = merged.get(k, False) or _parse_bool(s, k)

        flow_count = sum(1 for k in merged if merged.get(k))
        complete = flow_count == 4

        if complete:
            continue

        if mode == "strict":
            out.append(
                RuleViolation(
                    rule_id="PLAN-3.2.1-3.1",
                    message=(
                        f"业务链 {c} 四流合一未齐备（"
                        "须合同/发票/资金/物流货流可对应）。"
                    ),
                    severity="error",
                )
            )
        elif mode == "lenient":
            out.append(
                RuleViolation(
                    rule_id="PLAN-3.2.1-3.1",
                    message=(
                        f"业务链 {c} 四流未完全闭合（lenient：建议人工复核）。"
                    ),
                    severity="warning",
                )
            )
        else:  # observe
            out.append(
                RuleViolation(
                    rule_id="PLAN-3.2.1-3.1",
                    message=(
                        f"业务链 {c} 四流合一观察项：当前仅记录，"
                        "不自动否决（observe）。"
                    ),
                    severity="info",
                )
            )


def _check_financial(
    exts: list[dict[str, Any]],
    legal_name: str,
    out: list[RuleViolation],
) -> None:
    """PLAN-3.2.1-3.2 / PLAN-3.2-G5：财报两份、主体一致、时间窗（以 3.2.1 为准）。"""
    fss = [e for e in exts if e.get("document_type") == "financial_statement"]
    if len(fss) < 2:
        out.append(
            RuleViolation(
                rule_id="PLAN-3.2-G5",
                message="财务报表须提供上一年度与最近一季/月；当前份数不足或缺少资产负债表/利润表组合。",
                severity="error",
            )
        )
        return

    def _kind_bucket(s: dict[str, Any]) -> tuple[str | None, str | None]:
        st = s.get("structured") or {}
        k = st.get("statement_kind")
        b = st.get("period_bucket")
        if isinstance(k, str) and isinstance(b, str):
            return k, b
        return None, None

    prior_ok = {"balance_sheet": False, "income_statement": False}
    recent_ok = {"balance_sheet": False, "income_statement": False}
    for ex in fss:
        st = ex.get("structured") or {}
        ent = normalize_subject_name(st.get("entity_name"))
        ln = normalize_subject_name(legal_name)
        if ent and ln and ent != ln:
            out.append(
                RuleViolation(
                    rule_id="PLAN-3.2-G5",
                    message=f"财务报表主体名称与营业执照不一致：{ent!r} vs {ln!r}。",
                    severity="error",
                )
            )
        k, b = _kind_bucket(ex)
        if k in prior_ok and b == "prior_year":
            prior_ok[k] = True
        if k in recent_ok and b == "recent":
            recent_ok[k] = True

    if not (prior_ok["balance_sheet"] and prior_ok["income_statement"]):
        out.append(
            RuleViolation(
                rule_id="PLAN-3.2.1-3.2",
                message="缺少「上一年度」资产负债表与利润表成对材料。",
                severity="error",
            )
        )
    if not (recent_ok["balance_sheet"] and recent_ok["income_statement"]):
        out.append(
            RuleViolation(
                rule_id="PLAN-3.2.1-3.2",
                message="缺少「最近一季或一月」资产负债表与利润表成对材料。",
                severity="error",
            )
        )


def _check_system_history(exts: list[dict[str, Any]], out: list[RuleViolation]) -> None:
    """PLAN-3.2.1-3.3"""
    subs = [e for e in exts if e.get("document_type") == "system_subaccount_evidence"]
    for ex in subs:
        s = ex.get("structured") or {}
        if _parse_bool(s, "access_path_present"):
            return
        sid = s.get("subaccount_id")
        if isinstance(sid, str) and sid.strip():
            return
    out.append(
        RuleViolation(
            rule_id="PLAN-3.2.1-3.3",
            message="缺少可核验的系统历史交易数据（子账号/访问路径等）。",
            severity="error",
        )
    )


def _check_tax(
    exts: list[dict[str, Any]],
    out: list[RuleViolation],
) -> None:
    """PLAN-3.2.1-4.1"""
    def _periods(doc_types: set[str]) -> set[str]:
        buckets: set[str] = set()
        for e in exts:
            if e.get("document_type") not in doc_types:
                continue
            s = e.get("structured") or {}
            b = s.get("period_bucket")
            if isinstance(b, str):
                buckets.add(b)
        return buckets

    tr = _periods({"tax_return"})
    tp = _periods({"tax_payment_certificate"})
    need = {"prior_year", "recent"}
    if not need.issubset(tr):
        out.append(
            RuleViolation(
                rule_id="PLAN-3.2.1-4.1",
                message="纳税申报表须覆盖上一年度与最近一季/月对应材料。",
                severity="error",
            )
        )
    if not need.issubset(tp):
        out.append(
            RuleViolation(
                rule_id="PLAN-3.2.1-4.1",
                message="完税证明须覆盖上一年度与最近一季/月对应材料。",
                severity="error",
            )
        )
    shots = [
        e
        for e in exts
        if e.get("document_type") == "tax_invoicing_limit_screenshot"
    ]
    if not shots:
        out.append(
            RuleViolation(
                rule_id="PLAN-3.2.1-4.1",
                message="缺少税务开票额度截图。",
                severity="error",
            )
        )


def _worst_verdict(
    hard_missing: list[HardMissingItem],
    violations: list[RuleViolation],
) -> tuple[Verdict, str | None]:
    if hard_missing:
        return "fail", "存在硬缺失项，无法自动通过。"
    sevs = [v.severity for v in violations if v.severity]
    if any(s == "error" for s in sevs):
        return "fail", "规则未通过（见 rule_violations）。"
    if any(s == "warning" for s in sevs):
        return "needs_manual_review", "存在待人工复核项（warning）。"
    if any(s == "info" for s in sevs):
        return "needs_manual_review", "存在提示项（info），建议人工确认。"
    return "pass", "材料包规则检查通过（POV 子集）。"


def audit_qualification_bundle(
    bundle: QualificationBundle,
    *,
    audit_id: UUID,
    checked_at: datetime,
    optional_context: OptionalContext | None,
) -> AuditResult:
    """全量 bundle 审核：先执照，再 §3.2.1 分层规则。"""
    exts = list(bundle.extractions)
    as_of = audit_as_of_from_context(optional_context, checked_at)
    mode = _four_flows_mode(optional_context)

    hard_missing: list[HardMissingItem] = []
    violations: list[RuleViolation] = []

    lic = _primary_business_license(exts)
    legal_name = ""
    if lic is None:
        hard_missing.append(
            HardMissingItem(
                code="MISSING_BUSINESS_LICENSE",
                message="材料包中缺少可解析的营业执照（business_license）抽取结果。",
                field="qualification_bundle.extractions",
            )
        )
    else:
        legal_name = lic.legal_name or ""
        sub = audit_structured_license(
            lic,
            audit_id=audit_id,
            checked_at=checked_at,
            optional_context=optional_context,
        )
        hard_missing.extend(sub.hard_missing or [])
        violations.extend(sub.rule_violations or [])

    # 执照子审核失败时仍跑齐套性，便于「汇通」类多问题一次展示
    _check_id_cards(exts, as_of, violations)
    _check_site_material(exts, legal_name, as_of, violations)
    _check_transaction_chains(exts, mode, violations)
    _check_financial(exts, legal_name, violations)
    _check_system_history(exts, violations)
    _check_tax(exts, violations)

    verdict, summary = _worst_verdict(hard_missing, violations)

    return AuditResult(
        audit_id=audit_id,
        verdict=verdict,
        checked_at=checked_at,
        hard_missing=hard_missing or None,
        rule_violations=violations or None,
        summary_for_operator=summary,
    )
