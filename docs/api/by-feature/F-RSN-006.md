# F-RSN-006 — 租赁/产权（阶段 C-2）

## Summary

实现 **PLAN-3.2-G3、G4** 及 `rule_catalog` 中租赁、产权相关规则：承租人、权属、有效期与成套性；与 **§3.4**、**F-RSN-004** D-xx 一致。

## Contract / Interface

- **输入/输出**：同 `reasoning_input` → `audit_result` 通用约定。
- **与 F-RSN-008**：**产权无有效期**的兜底策略若主要落在 F-RSN-008，本簇须**接口一致**（同一 `rule_id` 语义不分裂）。

## Implementation Notes

- `hard_missing` 与材料包 `document_type` 映射须与 **F-RSN-003** 不冲突。

## Test Plan

- `pytest tests/reasoning/** -q`

## 交付记录（实现轮）

**范围**：仅 `src/specaudit/reasoning/bundle_rules.py`（租赁/产权校验）与 `tests/reasoning/test_f_rsn_006.py`、`tests/reasoning/test_f_rsn_002.py` 断言调整；**未改** `workspace/contract_docs/`（真源已在 **F-RSN-004**）。

**规则 ID 细化**

- 租赁专项失败：**PLAN-3.2-G3**（原笼统口径中的租赁维度）。
- 产权专项失败：**PLAN-3.2-G4**。
- **PLAN-3.2.1-2.2** 保留为「租赁/产权整体不满足」的**汇总**错误，兼容既有调用方。

**D-RSN-004-006**

- 产权 `valid_until` **不可解析** → **warning**（`PLAN-3.2-G4`），**不**单独因此判失败。
- **无明确有效期**时仍可通过该维度（与 `bundle_rules._prop_ok` / D-xx 叙述一致）；正例与 `needs_manual_review` 路径见测试。

**测试证据**

- `pytest tests/reasoning/test_f_rsn_006.py tests/reasoning/test_f_rsn_002.py` → **7 passed**。
- `pytest tests/reasoning` → **27 passed**（全量；以 CI 为准）。

**质量门禁**：`ruff check src/specaudit/reasoning tests/reasoning`；`mypy src/specaudit/reasoning`。

---

**未覆盖其他 Feature；合并由 Integrator 负责。**
