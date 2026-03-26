# SpecAudit 工作流：单一事实来源（Canonical）

本文件是仓库内 **AI 原生企业工作流** 的索引与优先级定义。具体条款以各路径原文为准；此处不重复全文。

## 阅读优先级（冲突时以上为准）

1. **本索引**：`docs/workflow-canonical.md`（当前文件）
2. **Cursor 内执行策略**：`.cursor/skills/enterprise-ai-workflow/SKILL.md`，并配合同目录 `reference.md`、`examples.md`
3. **可复制的工程资产与 Topology Gate 强制节点**：`enterprise-ai-workflow-template/README.md`，及其子目录 `sop/`、`prompts/`、`templates/`
4. **方法论与角色叙述（中文）**：仓库根目录 `AI 原生工作流规范 v3（Cursor 2026 兼容版）.md`

## Topology Gate

- **流程与产物路径**：以 `enterprise-ai-workflow-template/README.md` 中「Topology Gate 触发点（强制）」为准。
- **独立门禁实现与运维文档**：`topology_assets_pack_20260316_163932 copy/`（按实际接入范围选用）。

## 已废止文档

- **《AI 原生工作流规范 2.5》**（及曾用文件名如 `AI 原生工作流规范 2(1).5（1月29日更新）`）已由 **v3** 与上述模板链替代。说明见 `archive/workflow-spec-v2.5-superseded.md`。**勿**再以 2.5 为执行依据。

## API 文档（多 Feature Unit 并行）

- **按 Feature 拆分撰写、避免多人整文件改 openapi**：见 **`docs/api/by-feature/README.md`**（各 Agent 产出 `docs/api/by-feature/{FEATURE_ID}.md`，Integrator 合并入主文档）。
- **前端小工具（Gemini / 外部 Agent）**：技术栈与目录约定见 **`docs/api/GEMINI_FRONTEND_PROMPT.md`**（与 **`GEMINI_HANDOFF.md`** 配套）。

## 根目录入口

- **`AGENTS.md`**：给人与 Agent 的简短导航，指向本索引与 Skill。
