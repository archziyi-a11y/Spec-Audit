# F-RSN-011 — 门禁缺件「完整缺失列表」（执照 POV）

## Summary

在 **F-RSN-010** 已实现的 **阶段 1/2 编排** 与 **`audit_depth`** 语义不变前提下，将 **`audit_structured_license`** 从「命中第一类执照硬缺失即 return」改为 **「同一执照上可并存的硬缺失全部检测后，再一次性写入 `hard_missing`」**，使门禁缺件列表在 **执照子路径** 上与《门禁缺件完整列表实施计划》一致。

**与 F-RSN-010 关系**：**正交、并行保留**。F-RSN-010 管 **是否进入阶段 2** 与 **过期 severity**；F-RSN-011 管 **阶段 1 内执照 `hard_missing` 是否列全**。

## 范围（一期）

| 纳入 | 说明 |
|------|------|
| **`MISSING_USCC`**、**`MISSING_VALID_UNTIL`**（及其实现条件） | 须可 **同次响应** 同时出现 |
| **`PLAN-3.2-G2`（过期 / unparsed）** | 逻辑不变；**缺件优先于过期**（无有效 `valid_until` 时先缺件，不报过期） |

| 不纳入（二期 / 非目标） | 说明 |
|-------------------------|------|
| ETL `map_etl_error_to_audit_result` 多条 hard_missing | 见实施计划 §5.3 |
| 阶段 2 `_check_*` 跨类型缺件汇总 | 见实施计划 §4.2 |

## 规则 → 产物矩阵（相对 F-RSN-010 增量）

| 步骤 / 函数 | `hard_missing` 行为变化 |
|-------------|-------------------------|
| `audit_structured_license` | 执照 **多项硬缺失** 可 **同列表** 返回；不再因 USCC 缺失而跳过营业期限缺项检查 |

阶段 1/2 分界、`p0_gate` 过期为 warning 等：**仍以 F-RSN-010 文档为准**。

## Contract

- **`audit_result.hard_missing`**：类型不变（数组）；**元素个数** 在执照路径上可由 **1** 增至 **≥1**。
- **`optional_context`**：无新增字段要求（沿用 `audit_depth` 等）。

## Code anchors（交付后核对）

- `src/specaudit/reasoning/license_rules.py` — `audit_structured_license`
- `src/specaudit/reasoning/bundle_rules.py` — `audit_qualification_bundle`（执照子结果 merge）
- `tests/reasoning/test_f_rsn_011.py` — 新增用例

## Tests

- **`tests/reasoning/test_f_rsn_011.py`**：实施计划 §6.1 / handoff 验收矩阵 R1–R5（R1: 双缺件聚合；R2/R3: 单缺件回归；R4/R5: 过期 severity 回归）
- **回归**：`test_f_rsn_001.py`、`test_f_rsn_010.py` 须保持通过

## Status

- **in progress**：实现与测试已落地，待 Integrator 按流程回填 `features.json` 的 `topology_gate_evidence` 后标记 **done**。

## References

- `workspace/docs/门禁缺件完整列表实施计划.md`
- `workspace/feature_unit_handoff/F-RSN-011.md`
- `docs/api/by-feature/F-RSN-010.md`
