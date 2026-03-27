# F-RSN-007 — 财报/税务时间窗（阶段 C-3）

## Summary

实现 **PLAN-3.2-G5** 及财报、纳税申报、完税、开票额度等材料的时间窗口与表种规则；**时间基准唯一真源**以 **F-RSN-004** D-xx 为准，并与 **F-ETL-004** `financial_statement` 等结构化字段对齐。

## Contract / Interface

- **输入**：`qualification_bundle` 中财报/税务类 extraction；`optional_context` 中的审核与时间相关字段（见契约）。
- **输出**：`audit_result.rule_violations` / `hard_missing`。
- **依赖**：**F-ETL-004** 提供可验字段；若 ETL 某字段缺失，行为须符合 D-xx（fail vs `needs_manual_review`）。

## Implementation Notes

- 避免 §3.2 与 §3.2.1 条款在代码中**两套并行解释**；统一走 D-xx 裁决。

## Test Plan

- `pytest tests/reasoning/** -q`

## 交付记录（实现轮）

**范围**：`src/specaudit/reasoning/bundle_rules.py`（时间窗真源常量、`_extract_period_bucket()`、财报/税务共用集合）与 `tests/reasoning/test_f_rsn_007.py`；**未改** `workspace/contract_docs/`（口径以 **D-RSN-004-004**、**F-ETL-004** 字段为准）。

**统一口径**

- 时间窗枚举：**prior_year** / **recent**（与既有 `period_bucket` 语义对齐）。
- `_extract_period_bucket()`：优先读 **`period_bucket`**，并兼容 ETL 等价别名 **`tax_period_bucket`**、**`report_period_bucket`**。
- 财报与税务相关校验**复用同一时间窗解析路径**，避免重复分叉（对齐 **D-RSN-004-004**）。

**测试证据**

- `pytest tests/reasoning` → **30 passed**（含 `test_f_rsn_007.py`：财报窗与 F-ETL-004 最小字段联调、`PLAN-3.2.1-3.2` 缺失利润表、`tax_period_bucket` 别名边界）。

**质量门禁**：`ruff check src/specaudit/reasoning tests/reasoning`；`mypy src/specaudit/reasoning`。

---

**未覆盖其他 Feature；合并由 Integrator 负责。**
