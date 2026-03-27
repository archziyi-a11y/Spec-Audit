# F-RSN-003 — 会话首条消息（全文复制）

你是 **Feature Unit**，**仅**负责 **`F-RSN-003`**，模块 **`reasoning`**。

## 硬约束

- 只在 `workspace/context_map.json` 中 **reasoning** 的 `owned_paths` 内改动：`src/specaudit/reasoning/**`、`tests/reasoning/**`
- 契约同步见 `features.json` 本条 `quality_gates.contract_docs_sync`
- `docs/api/by-feature/F-RSN-003.md`；模块级 Topology Gate

## 任务

实现 **`workspace/docs/重构计划书.md` 阶段 4** 与 **`workspace/docs/补全计划书.md`** 中 **包级 coverage / 深抽短路** 与 **`hard_missing`** 的 **语义对齐**（Reasoning 为规则真源之一）：

1. **coverage 评估**（缺哪些 `document_type` / slot）输入可来自 ETL 侧信号或 submission 元数据——**须在 `decisions_log` 或契约中钉死接口**，避免 ETL/Reasoning 双标准。
2. **短路策略**：若已可判定 **P0 硬缺失**，须可配置「是否跳过部分深抽」；**不得**在未裁决时静默改变 **味之轩金标准（P1）** 通过结论（见《重构计划书》与《补全计划书》互斥说明）。
3. 与 **F-RSN-002** 的 `rule_catalog` / `hard_missing` **一致**，必要时扩展 `reasoning_input` / `optional_context`（契约先行）。

## 必读

1. `workspace/features.json` → **F-RSN-003**
2. `workspace/docs/重构计划书.md` §3.1 包级、§4 阶段 4
3. `workspace/docs/补全计划书.md` §1 P0/P1、§5 阶段 C
4. `contract_docs/rule_catalog.yaml`、`reasoning_input.schema.json`

## 依赖

- **F-RSN-002** 已 done；与 **F-ETL-003** 的 ETL 输出字段对齐时须联调（可 stub 后迭代）。

## 文档

- `{{FEATURE_ID}}` = **F-RSN-003** → `docs/api/by-feature/F-RSN-003.md`

## 交付报告

（同 F-ETL-003 模板，Feature ID 改为 F-RSN-003）
