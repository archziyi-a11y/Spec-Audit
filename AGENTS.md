# SpecAudit — Agent 与工作流导航

## 单一事实来源

执行 **企业 AI 原生工作流**（上下文闭环、契约优先、多角色分发、Topology Gate、交接物）时，先读：

**[`docs/workflow-canonical.md`](docs/workflow-canonical.md)**

该文件定义阅读优先级，并指向 Skill、模板包与 v3 规范。

## 快速路径

| 用途 | 路径 |
|------|------|
| 流程索引与优先级 | `docs/workflow-canonical.md` |
| 对话中按阶段执行 | `.cursor/skills/enterprise-ai-workflow/SKILL.md` |
| 复制到业务项目的模板 | `enterprise-ai-workflow-template/` |
| 方法论（中文） | `AI 原生工作流规范 v3（Cursor 2026 兼容版）.md` |
| v2.5 废止说明 | `archive/workflow-spec-v2.5-superseded.md` |
| 多 Agent 并行写 API 文档（按 Feature） | `docs/api/by-feature/README.md` |
| 前端小工具（Gemini：`frontend/`、超时、CORS、批量/导出登记） | `docs/api/GEMINI_FRONTEND_PROMPT.md`；**能力清单 §6.8**：`docs/api/frontend-integration.zh-CN.md` |

## 持久规则

Cursor 会从 `.cursor/rules/workflow-canonical.mdc` 加载与上述一致的指引（`alwaysApply: true`）。
