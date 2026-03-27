# F-RSN-005 — 身份证/执照有效期与主体字段（阶段 C-1）

## Summary

在 **F-RSN-004** 契约基线之上，于 Reasoning 侧实现 **PLAN-3.2-G1、G2** 及 `rule_catalog.yaml` 中本簇规则：**身份证/执照有效期**、**主体与人员相关字段**（法人、实控人、负责人等）与 **§3.4 主体归一**一致。

## Contract / Interface

- **输入**：`reasoning_input`、`qualification_bundle.extractions[]`、`optional_context`（审核基准日等以 D-xx 为准）。
- **输出**：`audit_result`（`rule_violations`、`hard_missing` 等按 `audit_result_schema.json`）。
- **真源**：`contract_docs/rule_catalog.yaml`；冲突以 **`decisions_log` D-xx** 为准。

## Implementation Notes

- 与 **F-RSN-001/002** 执照分支、**F-ETL** 抽取字段对齐；勿引入与契约不符的字段名。
- 默认行为：未在契约中开启的策略**不得**静默改变味之轩金标准（见《补全计划书》§1 P1）。

## Test Plan

- `pytest tests/reasoning/** -q`（本 Feature 新增/关联用例）
- 回归：`F-RSN-002`、`F-RSN-003` 相关测试不降级

## 交付记录（实现轮）

**范围**：仅 `src/specaudit/reasoning/bundle_rules.py` 与 `tests/reasoning/test_f_rsn_005.py`（及与 002/003 的联合回归）；**未改** `workspace/contract_docs/`（契约已在 **F-RSN-004** 钉死）。

**实现要点**

- 身份证规则扩展：从 `holder_role` / `person_role` / `id_holder_role` / `identity_role` 识别人员角色。
- **D-RSN-004-003**：默认仅强制 **法人、实控人** 证件路径；当 `optional_context.channel` 为 `principal_required`、`require_principal_id`、`strict_principal` 之一时，**额外**强制 **负责人** 证件；否则负责人不默认强制。
- 复用既有 **有效期** 语义（过期 → error 级；无法解析 → warning）与 **主体名称归一化**（NFC + trim + 连续空白折叠），与 **D-RSN-004-002** 一致。

**测试证据**

- `pytest tests/reasoning/test_f_rsn_005.py tests/reasoning/test_f_rsn_002.py tests/reasoning/test_f_rsn_003.py` → **9 passed**（本地验收命令）。
- `pytest tests/reasoning` → **24 passed**（全量 reasoning；以 CI 为准）。
- 覆盖：`PLAN-3.2-G1`（身份证过期、渠道要求负责人时缺失）、主体归一化（租赁承租方名称空白不影响匹配）。

**质量门禁**：`ruff check src/specaudit/reasoning tests/reasoning`；`mypy src/specaudit/reasoning`。

---

**未覆盖其他 Feature；合并由 Integrator 负责。**
