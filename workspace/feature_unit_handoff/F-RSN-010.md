# F-RSN-010 — 会话首条消息（全文复制）

你是 **Feature Unit**，**仅**负责 **`F-RSN-010`**，模块 **`reasoning`**。

## 硬约束

- 只在 **`src/specaudit/reasoning/**`、`tests/reasoning/**`** 与 **`workspace/contract_docs/**`（与本 Feature 相关的 optional_context / audit_result 等）** 内改动；**不**在 ETL、web 路由内实现业务分叉（HTTP 仅消费契约）。
- 合并前 **`pytest tests/reasoning`**、**ruff**、契约与实现一致。

## 任务

落实 **`workspace/docs/P0门禁与规则分阶段实施计划.md`**：

1. **W1**：盘点 `bundle_rules.audit_qualification_bundle`、`license_rules.audit_structured_license` 等，**填写 §6.1 规则→产物矩阵**（写入 PR 描述或 `docs/api/by-feature/F-RSN-010.md`）。
2. **W2～W3**：实现 **门禁段（阶段 1）跑满** 后再根据模式决定是否进入 **阶段 2**（`_check_id_cards` … `_check_tax`）；修正当前「包级 P0 立即 return、未含执照子审核 hard_missing」与 §2.2 命题 2 的差距。
3. **契约**：新增或映射 **`audit_depth`**（`p0_gate` | `p1_full`）或等价单开关；与 **`OptionalContext` pydantic**、`optional_context_schema.json` **同源**；**默认 `p1_full`** 以保持历史行为（若产品另有决定，记 **decisions_log D-xx**）。
4. **W4**：若仓库有 OpenAPI/前端 optional_context 示例，同步一行说明。
5. **W5**：单测覆盖两种模式；可选味之轩 zip 集成（密钥离线）。
6. **W6**：更新 **`docs/api/by-feature/F-RSN-010.md`**；重大行为变更 **追加 decisions_log D-xx**。

## 必读

1. `workspace/features.json` → **F-RSN-010**
2. **`workspace/docs/P0门禁与规则分阶段实施计划.md`**（全文）
3. **`workspace/docs/补全计划书.md`** §1（P0/P1）
4. 现状代码：`bundle_rules.py` 中 **`short_circuit_on_p0_hard_missing`** 与 **`_p0_package_missing_items`** 行为

## 依赖

- **F-RSN-003**（包级 coverage / 短路语义基线）

## 与通用 Prompt 的配合

1. **`docs/api/FEATURE_UNIT_PROMPT.md`** → **`F-RSN-010`**
2. **`enterprise-ai-workflow-template/prompts/feature-unit.prompt.md`** → **`[MODULE_ID]`** = **`reasoning`**

## 文档

- **`docs/api/by-feature/F-RSN-010.md`**

---

## 交付报告（可复制给 Integrator）

- **Feature ID**: `F-RSN-010`
- **规格真源**: `workspace/docs/P0门禁与规则分阶段实施计划.md`
- **实现摘要**:
  - **`OptionalContext.audit_depth`**: `p0_gate` | `p1_full`（默认全量，向后兼容）
  - **`_audit_depth()`**: 显式 `audit_depth` 优先；旧组合映射为 `p0_gate`
  - **`audit_qualification_bundle()`**: 阶段 1 跑满 → `p0_gate` 则返回 → `p1_full` 继续阶段 2
- **契约**: `workspace/contract_docs/optional_context_schema.json`（`audit_depth` 枚举）；**decisions_log**: **D-RSN-010**
- **文档**: `docs/api/by-feature/F-RSN-010.md`（含 §6.1 矩阵与口径）
- **测试结果**（本地）: `pytest tests/reasoning` — **39 passed**；`ruff check src/specaudit/reasoning tests/reasoning` — 通过
- **Topology Gate**:
  - **gate_decision**: `pass`
  - **policy_version**: `topology_assets_pack_20260316_163932`
  - **run_id**: `d3fdc1cc-8b46-4b55-9913-5ab6a0d106d2`
  - **artifacts**: `reports/topology-gate-result.json`、`reports/topology-gate.sarif`、`reports/metrics/topology-gate-metrics.json`
  - **by_feature_doc**: `docs/api/by-feature/F-RSN-010.md`
