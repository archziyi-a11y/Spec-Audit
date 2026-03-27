# F-RSN-003 — 包级 coverage / 深抽短路 与 hard_missing 语义对齐

## Summary

本特性在 Reasoning（规则真源之一）侧补齐：

- **包级 coverage 评估**：在材料包（`qualification_bundle`）维度判断缺哪些关键 `document_type`（P0 初筛口径）。
- **短路策略（可配置）**：当已可判定 **P0 硬缺失** 时，允许短路跳过后续深检查/规则枚举，避免成本与噪声；默认关闭，避免静默影响 **味之轩（P1 金标准）** 通过结论。
- **接口钉死**：coverage 输入既可来自 `qualification_bundle.extractions[].document_type`，也可来自 ETL/编排侧信号 `optional_context.coverage_signal.document_types_present`，并在契约中明确“谁是真源”。

## Contract / Interface

### Input

- **主输入**：`reasoning_input` 的 `qualification_bundle` 分支（见 `workspace/contract_docs/reasoning_input.schema.json`）。
- **新增 optional_context 字段**（见 `workspace/contract_docs/optional_context_schema.json`）：
  - `enable_package_coverage`：是否启用包级 coverage（默认 false）
  - `coverage_profile`：`p0_screening` / `p1_gold`（仅在 enable=true 时生效）
  - `coverage_signal.document_types_present`：来自 ETL/编排/提交元数据的“材料包存在的类型集合”
  - `short_circuit_on_p0_hard_missing`：是否在 P0 硬缺失已判定时短路（默认 false）

### Truth source（避免双标准）

- 若提供 `optional_context.coverage_signal.document_types_present`，Reasoning 以其为“材料包是否存在某 `document_type`”的真源。
- 未提供时，Reasoning 退化为从 `qualification_bundle.extractions[].document_type` 汇总。

### Output

- 沿用 `audit_result_schema.json`：
  - coverage 发现的“缺关键类型”以 `hard_missing[].code = MISSING_DOC_TYPE_*` 表达（P0 初筛）。
  - 若短路启用：返回 `verdict=fail` + `hard_missing`，并跳过 `rule_violations` 枚举（为降噪/降本设计）。

## Implementation Notes

- 默认行为不变：未显式开启 `enable_package_coverage` 时，不新增任何 hard_missing/短路路径。
- P0 初筛缺类集合（最小集合）在 `src/specaudit/reasoning/bundle_rules.py` 内固化为 `P0_REQUIRED_DOC_TYPES`。

## Test Plan

- `pytest tests/reasoning/test_f_rsn_003.py -q`
- 回归：`pytest tests/reasoning/test_f_rsn_002.py -q`（味之轩 pass 不变）

