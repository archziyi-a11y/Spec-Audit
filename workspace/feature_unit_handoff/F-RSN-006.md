# F-RSN-006 — 会话首条消息（全文复制）

你是 **Feature Unit**，**仅**负责 **`F-RSN-006`**，模块 **`reasoning`**。

## 硬约束

- 只在 `workspace/context_map.json` 中 **reasoning** 的 `owned_paths` 内改动：`src/specaudit/reasoning/**`、`tests/reasoning/**`
- 契约同步见 `features.json` 本条 `quality_gates.contract_docs_sync`
- `docs/api/by-feature/F-RSN-006.md`；模块级 Topology Gate
- **必读 `F-RSN-004` 产出的 D-xx**，实现不得与契约冲突

## 任务

**阶段 C 第二轮 — 簇 2**：**租赁 / 产权**（**PLAN-3.2-G3、G4** 及 `rule_catalog` 对应项）：承租人、权属、有效期与材料成套性（与 `hard_missing`、submission 结构一致）。

1. 实现规则与证据链（引用 extraction 字段）；与 §3.4 中**产权无有效期**策略衔接处按 D-xx 处理（若逻辑主要在 **F-RSN-008**，本簇须**接口一致、无矛盾**）。
2. `tests/reasoning/**` 覆盖租赁/产权正例与负例路径。

## 必读

1. `workspace/features.json` → **F-RSN-006**
2. **F-RSN-004** 的 **D-xx** + `contract_docs`
3. `workspace/docs/计划书.md` §3.2、§3.2.1（与租赁/产权相关条）
4. `contract_docs/rule_catalog.yaml`

## 依赖

- **F-RSN-004** done。

## 与通用 Prompt 的配合

1. **`docs/api/FEATURE_UNIT_PROMPT.md`** → 替换 **`{{FEATURE_ID}}`** 为 **`F-RSN-006`**
2. **`enterprise-ai-workflow-template/prompts/feature-unit.prompt.md`** → **`[MODULE_ID]`** = **`reasoning`**

## 文档

- **`docs/api/by-feature/F-RSN-006.md`**

## 交付报告

（同 `feature-unit.prompt.md` 模板；Feature ID：**F-RSN-006**）
