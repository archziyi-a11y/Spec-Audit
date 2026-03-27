# F-RSN-008 — 四流、交易链、hard_missing 与产权兜底（阶段 C-4）

## Summary

补齐 **§3.2.1** 与 `rule_catalog` 中剩余自动化相关项：**四流合一**、**两套交易链**、**hard_missing** 与成套性、**产权无有效期**兜底；与 **F-RSN-002**（`optional_context.four_flows_strictness` 等）、**F-RSN-003**（coverage/短路/hard_missing）**增量衔接**。

## Contract / Interface

- **四流 / 交易链**：最小可验字段、`needs_manual_review` 以 D-xx + `error_codes.yaml` 为准。
- **hard_missing**：与 submission / bundle 结构一致，不重复不矛盾。

## Implementation Notes

- 多 Agent 并行（005/006/007/008）合并时注意 **`bundle_rules.py`** 冲突，由 Integrator 或先合并者协调。
- 味之轩金标准回归须保持 **P1 通过** 口径（见《补全计划书》）。

## Test Plan

- `pytest tests/reasoning/** -q`
- 回归：F-RSN-002、F-RSN-003 关键用例

## 交付记录（实现轮）

**范围**：`src/specaudit/reasoning/bundle_rules.py`（与 005/006/007 合并后的四流、双链、hard_missing/短路衔接）及 **`tests/reasoning/test_f_rsn_008.py`**；回归 **`test_f_rsn_002` / `test_f_rsn_003`**。

**专项用例（`test_f_rsn_008.py`）**

- **`four_flows_strictness=strict`**：四流不齐 → **fail**，`PLAN-3.2.1-3.1`，**severity=error**。
- **`four_flows_strictness=observe`**：四流不齐 → **needs_manual_review**，**severity=info**。
- **两套交易链**：缺少第 2 套链路 → 失败（业务链 2 缺失）。
- **P0 hard_missing**：`document_type` 映射落在 `qualification_bundle.extractions[]`；**短路**路径下 **`rule_violations` 为空**（与 F-RSN-003 策略一致）。

**测试证据**

- `pytest tests/reasoning/test_f_rsn_008.py tests/reasoning/test_f_rsn_002.py tests/reasoning/test_f_rsn_003.py` → **10 passed**。
- `pytest tests/reasoning` → **34 passed**（全量；以 CI 为准）。
- 全仓 `pytest` → **72 passed**（本地验收）。

**质量门禁**：`ruff check src/specaudit/reasoning tests/reasoning`；`mypy src/specaudit/reasoning`。

---

**未覆盖其他 Feature；合并由 Integrator 负责。**
