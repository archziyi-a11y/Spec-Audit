# 按 Feature 拆分的 API 文档补充（Feature Unit 各自撰写）

当 **多个 Feature Unit Agent 并行** 起草对外文档时：**每人只写自己负责的 Feature**，避免互相覆盖 `openapi.yaml` 全文。

## 规则

1. **在会话首条消息中写明**你的 **Feature ID**（如 `F-RSN-002`），且**只**扩展与本 Feature 相关的契约说明与示例。
2. **产出物**（推荐）：
   - 本目录下 **`{FEATURE_ID}.md`**（例如 `F-RSN-002.md`）：说明该 Feature 涉及的 **请求/响应片段**、**错误码**、**前端展示要点**、**示例 JSON 路径**。
   - 可选：`docs/api/examples/` 下带前缀的示例，如 `audit_result.fail-F-RSN-002.json`（命名自定，但须在 `{FEATURE_ID}.md` 中引用）。
3. **不要**在未协调的情况下整文件替换 `docs/api/openapi.yaml` / `frontend-integration.zh-CN.md`；全量合并由 **Integrator** 完成，或单人负责 openapi 时再改主文件。
4. 若你的 Feature **就是** HTTP/Skill 编排（F-SKL-*），可独占编辑主 `openapi.yaml` 的 `paths`，但仍建议在合并前用 **PR/说明** 避免冲突。

## 分工参考（与 `workspace/features.json` 对齐）

| Feature ID | 文档侧重（须在 `{FEATURE_ID}.md` 写清） |
|------------|----------------------------------------|
| **F-ETL-001** | 单文件执照抽取、`business_license` 字段、ETL 侧错误码、VLM/媒体与 `payload_ref` 约定 |
| **F-ETL-002** | `qualification_submission` / `qualification_bundle` / `extraction_record`、`document_type` 枚举、多文件与魔数边界 |
| **F-RSN-001** | `reasoning_input` 的 `structured_license` / `etl_error` 分支、`audit_result` 基础形态与映射 |
| **F-RSN-002** | `rule_catalog`、`rule_violations.rule_id`（PLAN-*）、`qualification_bundle` 主路径、`optional_context`（含 `four_flows_strictness`）与 verdict/severity 展示 |
| **F-SKL-001** | 编排 ETL+Reasoning 的 HTTP/Skill 对外路径、`openclaw_skill_surface` 对齐、`audit_result`/`skill_error` 互斥 |
| **F-SKL-002** | 从目录/宿主构建 `qualification_submission`、`.WeDrive`/不可解析 `skill_error`、端到端流程与集成级 Topology 说明 |

Integrator：将 `by-feature/*.md` 与示例并入 `openapi.yaml`、`frontend-integration.zh-CN.md`，并统一 `info.version`。
