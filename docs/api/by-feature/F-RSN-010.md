# F-RSN-010 — P0 门禁与规则分阶段

## Summary

本次实现将 `qualification_bundle` 审核改为「**阶段1门禁跑满后再决定是否进入阶段2**」：

- 新增 `optional_context.audit_depth`：`p0_gate | p1_full`，默认 `p1_full`（保持历史全量行为）。
- `p0_gate` 下执行阶段1（包级缺类 + 执照子审核）后直接返回，不再执行 `_check_id_cards`～`_check_tax`。
- **门禁业务语义（产品）**：`p0_gate` 下 **「缺件」类**仍可导致 `fail`（`hard_missing`）；**执照已过期**（`PLAN-3.2-G2`）记为 **warning**，不单独因过期将整体判为 `fail`（与 `p1_full` 下过期为 **error** 区分）。
- 兼容历史字段组合：`enable_package_coverage=true + coverage_profile=p0_screening + short_circuit_on_p0_hard_missing=true` 自动映射为 `p0_gate`。

## 6.1 规则 → 产物矩阵（实现口径）

| 步骤 / 函数 | 写入 `hard_missing` | 写入 `rule_violations` | 阶段 |
|-------------|---------------------|-------------------------|------|
| `_p0_package_missing_items` | ✓ | — | 1 |
| 执照缺失（`MISSING_BUSINESS_LICENSE`） | ✓ | — | 1 |
| `audit_structured_license` | ✓（如 `MISSING_USCC`/`MISSING_VALID_UNTIL`） | ✓（如 `PLAN-3.2-G2`；**过期在 `p0_gate` 为 warning，在 `p1_full` 为 error**） | 1 |
| `_check_id_cards` | — | ✓ | 2 |
| `_check_site_material` | — | ✓ | 2 |
| `_check_transaction_chains` | — | ✓ | 2 |
| `_check_financial` | — | ✓ | 2 |
| `_check_system_history` | — | ✓ | 2 |
| `_check_tax` | — | ✓ | 2 |

## Contract

- `workspace/contract_docs/optional_context_schema.json`
  - 新增 `audit_depth` 枚举与默认值 `p1_full`。
- `src/specaudit/reasoning/models.py`
  - `OptionalContext` 新增 `audit_depth: Literal["p0_gate", "p1_full"] | None`。

## Code anchors

- `src/specaudit/reasoning/bundle_rules.py`
  - 新增 `_audit_depth`（新字段优先 + 旧字段兼容映射 + 默认 `p1_full`）。
  - `audit_qualification_bundle` 短路点后移：先完成阶段1，再按 `audit_depth` 决定是否进入阶段2。

## Tests

- 新增：`tests/reasoning/test_f_rsn_010.py`
  - `p0_gate` 会先执行执照子审核（可见 `MISSING_VALID_UNTIL`）；
  - `p0_gate` 不执行阶段2规则（例如链路缺失场景仍可在门禁通过时返回 `pass`）；
  - 旧字段组合仍兼容映射为 `p0_gate`。

## 6.2 为何有时 `hard_missing` 只有一条？

- **`audit_structured_license`** 对执照采用**顺序校验、遇错早退**：例如先缺统一社会信用代码（`MISSING_USCC`）则**直接返回**，不会再继续检查营业期限等，因此一次响应里往往**只有最先命中的一类**硬缺失。
- **闭合后**：见 **`F-RSN-011`**（[`docs/api/by-feature/F-RSN-011.md`](F-RSN-011.md)）— 执照路径上改为**收集式多缺项**，与本文阶段 1/2 编排**正交**。
- **ETL 失败映射**（`etl_error_mapping.map_etl_error_to_audit_result`）对多数码只附**一条**代表性 `HardMissingItem`（如 `ILLEGIBLE_SCAN`），不是「枚举全部缺件」。
- **包级缺类**（`enable_package_coverage` + `p0_screening`）在开启时，`_p0_package_missing_items` 可对**多类**文档各生成一条，列表可长于 1。

## Status

- feature 代码与测试已完成，待 Integrator 按流程补 `features.json` 状态与 Topology Gate 证据。
