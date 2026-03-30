# F-RSN-013 — 会话首条消息（全文复制 · 产品门控）

> **门控**：**产品未书面签「门禁缺件全景 §2 期4」前，不得将本 Feature 标 done 或按下列 WBS 大改代码。** 若范围并入 **F-RSN-012**，请将 **`features.json` 中本 Feature 标 `cancelled`** 并在 **`decisions_log`** 说明。

你是 **Feature Unit**，**仅**负责 **`F-RSN-013`**，模块 **`reasoning`**（签后生效）。

## 硬约束

- 只在 **`src/specaudit/reasoning/**`、`tests/reasoning/**`** 内改动；契约变更须同步 **`audit_result_schema.json`**、**`optional_context_schema.json`**（及 OpenAPI 描述，Integrator 合并）。
- **不复制** 阶段 2 全规则（身份证/交易链/税务等 **完整** `_check_*`）；仅允许 **coverage 信号** 或 **轻量枚举** 产生 **跨类型缺类提示**，与 **`decisions_log` D-xx** 列明的清单一致。
- **依赖 `F-RSN-010`、`F-RSN-012` done**（`features.json`）。
- 合并前 **`pytest tests/reasoning`**、**`ruff check`** 通过。

## 规格真源（签后必读）

1. **`workspace/docs/门禁缺件全景愿景-分期与Feature.md`** — §2 **期4**、§3（若单独拆 DoD 则同步本文档）。
2. **`docs/api/by-feature/F-RSN-013.md`**
3. **`bundle_rules.audit_qualification_bundle`** — **`audit_depth`** 与阶段边界（**F-RSN-010**）。

## 任务（WBS · 签后展开）

### W1 — 范围钉死

- 产品签字：**在哪些 `audit_depth`/开关下**、**提示哪些 doc 类型**、**与 `hard_missing` / `rule_violations` 的边界**。

### W2 — 实现

- 在 **不跑满阶段 2** 的前提下，增加 **可解释的** 缺类提示（字段位置、severity 由 D-xx 定）。

### W3 — 测试与文档

- **`tests/reasoning/test_f_rsn_013.py`**（或等价）；**`docs/api/by-feature/F-RSN-013.md`**；**D-RSN-013**。

### W4 — Topology Gate

- Integrator 补齐 **`topology_gate_evidence`**。

## 非目标

- 替代 **F-RSN-012** 包级缺类与 **`MISSING_BUSINESS_LICENSE`** 合并逻辑（除非产品明确合并 Feature）。

## 与通用 Prompt 的配合

1. **`docs/api/FEATURE_UNIT_PROMPT.md`** → **`F-RSN-013`**
2. **`feature-unit.prompt.md`** → **`[MODULE_ID]`** = **`reasoning`**

---

## 交付报告（签后填）

- **Feature ID**: `F-RSN-013`
- **产品签路径/日期**: （待填）
- **实现摘要**: （待填）
- **decisions_log**: **D-RSN-013**
- **Topology Gate**: （待填）
