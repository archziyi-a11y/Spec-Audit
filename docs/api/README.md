# SpecAudit HTTP / Skill API 文档（模板骨架）

本目录供 **Feature Unit / Integrator** 填充，作为对外 HTTP 层与 **外部前端 Agent（如 Gemini）** 的**唯一契约真源**。字段须与 `workspace/contract_docs/` 保持一致；变更时先改契约再改本文档。

| 文件 | 说明 |
|------|------|
| `openapi.yaml` | OpenAPI 3.0；`components.schemas` 与 `audit_result_schema`、`error_envelope`、`openclaw_skill_surface`、`qualification_submission`、`optional_context` 对齐 |
| `frontend-integration.zh-CN.md` | 业务流、页面建议、错误文案、非目标 — **给前端实现用** |
| `examples/*.json` | 脱敏示例响应（成功 / 失败 / skill_error） |
| `by-feature/README.md` | **多 Agent 并行时**：每人只写自己 Feature 的补充说明与分工表 |
| `by-feature/{FEATURE_ID}.md` | 各 Feature Unit 独立产出（如 `F-RSN-002.md`），由 Integrator 合并入主文档 |
| `FEATURE_UNIT_PROMPT.md` | 给 Feature Unit 的起草提示词（**含 `{{FEATURE_ID}}` 占位；只负责本分发 Feature**） |
| `GEMINI_HANDOFF.md` | 交给 Gemini/外部前端的 **打包清单、禁令句、演示范围、Architect 决策（单步 zip、workspace/data、错误分层）** |
| `GEMINI_FRONTEND_PROMPT.md` | **生成 `frontend/` 小工具时用**：固定 **Vite+React+TS、`frontend/`、Base URL、超时≥60s、CORS 端口**；含可复制首条消息 |
| `FASTAPI_IMPLEMENTATION_PLAN.md` | **FastAPI 落地计划书**（与 `openapi` / `GEMINI_HANDOFF` 对齐；依赖、模块布局、zip→submission、验收与实施顺序） |
| `FASTAPI_WEB_FEATURE_PROMPT.md` | **可单独分发给 Agent**：HTTP 小工具功能模块任务（边界、DoD、门禁、步骤、交付报告；与计划书配套） |
| `DISTRIBUTION_PROMPT_F_WEB_001.md` | **已填 F-WEB-001** 的「复制即用」会话首条消息（见文内 **——— 复制开始/结束 ———**） |
| `INTEGRATION_REPORT_F_WEB_001.md` | Integrator 对 **F-WEB-001** 的模块级验收报告（归档；与 `features.json` 证据互指） |
| `frontend/README.md`（仓库根） | **POV 前端**（Vite+React+TS）：`npm run dev`、`.env.example`、与后端联调 |

## 约定

- **基线**：`CONTRACT_BASELINE_POV_*`（见 `workspace/decisions_log.md` D-POV-007）。
- **实际 Base URL**：实现后写入 `openapi.yaml` → `servers`（POV 常用 `http://127.0.0.1:8000`）。
- **与 OpenClaw**：逻辑上与 `contract_docs/openclaw_skill_surface.yaml` 的 `entry.request/response` 同构；HTTP 层可增加 `optional_context` 等 JSON 字段（与契约一致）。

## 下一步

1. **多 Feature Unit 并行写文档**：每人按 `FEATURE_UNIT_PROMPT.md` 填写 **`{{FEATURE_ID}}`**，产出 **`by-feature/{FEATURE_ID}.md`**；**Integrator** 合并进 `openapi.yaml` / `frontend-integration.zh-CN.md`。
2. 实现 FastAPI/Starlette 等路由时，从 `openapi.yaml` 生成或手写 handler，并做 **契约测试**（响应 JSON 校验 `jsonschema`）。
3. 将定稿的 `docs/api/`（含 `by-feature/`）、**`GEMINI_HANDOFF.md`** 与 **`GEMINI_FRONTEND_PROMPT.md`** 一并打包给外部前端 Agent（生成 `frontend/` 时）。**一键 zip**：见 **`PACK_FOR_GEMINI.md`**（脚本产出 **`dist/gemini-handoff.zip`**）。
