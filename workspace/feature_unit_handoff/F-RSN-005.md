# F-RSN-005 — 会话首条消息（全文复制）

你是 **Feature Unit**，**仅**负责 **`F-RSN-005`**，模块 **`reasoning`**。

## 硬约束

- 只在 `workspace/context_map.json` 中 **reasoning** 的 `owned_paths` 内改动：`src/specaudit/reasoning/**`、`tests/reasoning/**`
- 契约同步见 `features.json` 本条 `quality_gates.contract_docs_sync`
- `docs/api/by-feature/F-RSN-005.md`；模块级 Topology Gate
- **必须先完成并阅读 `F-RSN-004`**：`decisions_log` 中 §3.4 相关 **D-xx** 与 `contract_docs` 已钉死；**不得**与本批裁决冲突

## 任务

**阶段 C 第二轮 — 簇 1**：**身份证 / 营业执照有效期**、**主体与人员字段**（对齐 **`workspace/docs/计划书.md` §3.2** 及 **PLAN-3.2-G1、G2** 与 `rule_catalog.yaml` 对应项）。

1. 在 **`bundle_rules.py` / 相关规则模块** 中实现或补全：证件有效期、执照有效期、法人/实控人/负责人字段与 §3.4、D-xx 一致的主体归一策略。
2. **负例与味之轩金标准**：`tests/reasoning/**` 覆盖；不得静默破坏 **F-RSN-002/003** 已约定行为。
3. 若 `rule_catalog` 中某条仍需分期：在 **`decisions_log`** 记 **defer**（通常应已在本轮前的契约轮完成占位）。

## 必读

1. `workspace/features.json` → **F-RSN-005**
2. **`workspace/feature_unit_handoff/F-RSN-004.md`** 对应的 **D-xx** 与当前 `contract_docs` 基线
3. `workspace/docs/计划书.md` §3.2、§3.4（引用处）
4. `contract_docs/rule_catalog.yaml`、`reasoning_input.schema.json`、`optional_context_schema.json`

## 依赖

- **F-RSN-004** done（契约轮）。

## 与通用 Prompt 的配合

1. 将 **`docs/api/FEATURE_UNIT_PROMPT.md`** 全文贴为会话首条或紧随其后，把所有 **`{{FEATURE_ID}}`** 替换为 **`F-RSN-005`**。
2. 将 **`enterprise-ai-workflow-template/prompts/feature-unit.prompt.md`** 中的 **`[MODULE_ID]`** 换为 **`reasoning`**。

## 文档

- `{{FEATURE_ID}}` = **F-RSN-005** → `docs/api/by-feature/F-RSN-005.md`

## 交付报告

（同 `feature-unit.prompt.md` 报告模板；首行 Feature ID：**F-RSN-005**）
