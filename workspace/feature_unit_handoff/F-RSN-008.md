# F-RSN-008 — 会话首条消息（全文复制）

你是 **Feature Unit**，**仅**负责 **`F-RSN-008`**，模块 **`reasoning`**。

## 硬约束

- 只在 `workspace/context_map.json` 中 **reasoning** 的 `owned_paths` 内改动：`src/specaudit/reasoning/**`、`tests/reasoning/**`
- 契约同步见 `features.json` 本条 `quality_gates.contract_docs_sync`
- `docs/api/by-feature/F-RSN-008.md`；模块级 Topology Gate
- **必读 F-RSN-004 的 D-xx**；与 **F-RSN-005/006/007** 并行时，合并前协调 **`bundle_rules` / `rule_catalog` 冲突**（Integrator 仲裁）

## 任务

**阶段 C 第二轮 — 簇 4**：**四流合一**、**两套交易链**、**hard_missing** 与成套性、**产权无有效期**兜底（§3.4 与 `rule_catalog` 中剩余项；与 **F-RSN-002/003** 已落地部分**增量衔接**）。

1. 实现或补全：`four_flows_strictness` / 四流最小字段、`needs_manual_review` 策略、两套交易链判定、P0 级 `hard_missing` 与材料包结构映射（计划书 §3.2.1）。
2. **产权无有效期**：按 D-xx 实现通过/人工/缺字段分支（若与 F-RSN-006 交叉，保持单一真源）。
3. `tests/reasoning/**`；回归 **F-RSN-002/003** 相关用例不降级。

## 必读

1. `workspace/features.json` → **F-RSN-008**
2. **F-RSN-004** D-xx；`docs/api/by-feature/F-RSN-002.md`、`F-RSN-003.md`
3. `workspace/docs/计划书.md` §3.2.1
4. `contract_docs/rule_catalog.yaml`、`error_codes.yaml`

## 依赖

- **F-RSN-004** done。

## 与通用 Prompt 的配合

1. **`docs/api/FEATURE_UNIT_PROMPT.md`** → **`{{FEATURE_ID}}`** = **`F-RSN-008`**
2. **`enterprise-ai-workflow-template/prompts/feature-unit.prompt.md`** → **`[MODULE_ID]`** = **`reasoning`**

## 文档

- **`docs/api/by-feature/F-RSN-008.md`**

## 交付报告

（同 `feature-unit.prompt.md` 模板；Feature ID：**F-RSN-008**）
