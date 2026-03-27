# F-RSN-007 — 会话首条消息（全文复制）

你是 **Feature Unit**，**仅**负责 **`F-RSN-007`**，模块 **`reasoning`**。

## 硬约束

- 只在 `workspace/context_map.json` 中 **reasoning** 的 `owned_paths` 内改动：`src/specaudit/reasoning/**`、`tests/reasoning/**`
- 契约同步见 `features.json` 本条 `quality_gates.contract_docs_sync`
- `docs/api/by-feature/F-RSN-007.md`；模块级 Topology Gate
- **必读 F-RSN-004 的 D-xx**；与 **ETL 财报字段**对齐时以 `contract_docs` + **`F-ETL-004`** 产出为准

## 任务

**阶段 C 第二轮 — 簇 3**：**财报 / 税务时间窗**与报表种类（**PLAN-3.2-G5**、§3.2.1 税务与财报相关条）：`optional_context` 与规则输入中的**时间基准**须与 **F-RSN-004** 裁决一致；`financial_statement` extraction 字段与规则引用一致。

1. 实现 `rule_catalog` 中本簇 PLAN-*；处理「上一年度 / 本年度截至上月 / 最近一季或一月」等口径在代码中的**唯一真源**（来自 D-xx）。
2. 与 **F-ETL-004** 已落地的 xlsx/结构化字段联调或 stub 边界在 `tests/reasoning` 中说明。
3. `pytest tests/reasoning/**` 覆盖。

## 必读

1. `workspace/features.json` → **F-RSN-007**
2. **F-RSN-004** D-xx；**F-ETL-004** 相关契约与 `docs/api/by-feature/F-ETL-004.md`（若存在）
3. `workspace/docs/计划书.md` §3.2、§3.2.1
4. `contract_docs/rule_catalog.yaml`、`optional_context_schema.json`

## 依赖

- **F-RSN-004** done；**F-ETL-004** done（财报结构化事实；若未 done，仅实现不依赖新字段的分支并在报告中说明）。

## 与通用 Prompt 的配合

1. **`docs/api/FEATURE_UNIT_PROMPT.md`** → **`{{FEATURE_ID}}`** = **`F-RSN-007`**
2. **`enterprise-ai-workflow-template/prompts/feature-unit.prompt.md`** → **`[MODULE_ID]`** = **`reasoning`**

## 文档

- **`docs/api/by-feature/F-RSN-007.md`**

## 交付报告

（同 `feature-unit.prompt.md` 模板；Feature ID：**F-RSN-007**）
