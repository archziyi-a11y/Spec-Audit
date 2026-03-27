# 阶段 C 两轮分发（§3.4 + Reasoning 全量）

**上位说明**：`workspace/docs/补全计划书.md` §5 **阶段 C**、`workspace/docs/计划书.md` §3.4。

## 顺序

| 轮次 | Feature ID | 角色 | 允许改动 | handoff |
|------|------------|------|----------|---------|
| **第一轮（契约）** | **F-RSN-004** | Architect / Integrator | `decisions_log.md`、`contract_docs/**`；**禁止** `src/specaudit/**`、`tests/**` | [F-RSN-004.md](F-RSN-004.md) |
| **第二轮（并行实现）** | **F-RSN-005**～**008** | Feature Unit | `src/specaudit/reasoning/**`、`tests/reasoning/**` + 契约同步 | 各 `F-RSN-00x.md` |

**硬门禁**：**F-RSN-005～008** 在 **`features.json` 中依赖 `F-RSN-004`**；第一轮 **done** 后再发第二轮会话。

## 第二轮簇划分（与 `features.json` 一致）

| ID | 簇 | 侧重 |
|----|-----|------|
| F-RSN-005 | C-1 | 身份证/执照、主体与人员（G1/G2） |
| F-RSN-006 | C-2 | 租赁/产权（G3/G4） |
| F-RSN-007 | C-3 | 财报/税务时间窗（G5）；依赖 **F-ETL-004** |
| F-RSN-008 | C-4 | 四流、两套交易链、hard_missing、产权无有效期兜底 |

## Agent 可执行提示词（第二轮标准组合）

1. 打开 **`F-RSN-005.md`**（或 006/007/008）**全文复制**为会话首条。
2. 复制 **`docs/api/FEATURE_UNIT_PROMPT.md`**，将 **`{{FEATURE_ID}}`** 替换为本次 id。
3. 复制 **`enterprise-ai-workflow-template/prompts/feature-unit.prompt.md`**，将 **`[MODULE_ID]`** 替换为 **`reasoning`**。

**第一轮（F-RSN-004）**：以 **`F-RSN-004.md`** 为会话首条即可；不必强制贴实现向的 `feature-unit.prompt.md` 全文（见该文件内说明）。

## 规格摘要

- **`docs/api/by-feature/F-RSN-004.md`**～**`F-RSN-008.md`**
