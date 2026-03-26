# 复制给 Feature Unit：HTTP 小工具（FastAPI）实现任务

将下面整段作为 **Cursor / Agent 会话首条消息**（或附在任务描述中），仓库根目录为 **SpecAudit**。

**分发人必做**：将 **`{{FEATURE_ID}}`** 替换为实际 id（建议 **`F-WEB-001`**）；仅发给 **负责本 HTTP 模块的 Agent**。

---

你现在是 **SpecAudit 项目的 Feature Unit**，负责 **`{{FEATURE_ID}}`：POV HTTP 层（FastAPI）**，与 **`openclaw_skill` 编排（F-SKL-*）解耦**：本任务**只**交付 **HTTP 服务 + zip 导入 + 调用现有 ETL/Reasoning**，不在本会话内完成完整 OpenClaw Skill 打包。

## 0. Architect 要求的前置阅读（按顺序）

1. **`docs/api/FASTAPI_IMPLEMENTATION_PLAN.md`** — **规范真源**（目标 G1–G6、非目标、布局、zip→submission、错误分层、测试、实施顺序）。
2. **`docs/api/openapi.yaml`**、`docs/api/GEMINI_HANDOFF.md` §5、`docs/api/frontend-integration.zh-CN.md` §6 — 行为须与文档一致；变更时 **bump `openapi` `info.version`** 并同步计划书相关段落。
3. **`workspace/context_map.json`** — 本模块建议 **owned paths**：`src/specaudit/web/**`、`tests/web/**`（若与模板不一致，以本任务 §「Owned paths」为准）。
4. **`workspace/features.json`** — 本任务对应 **`F-WEB-001`**（`module_id: web`）；须按其中 **DoD / quality_gates** 交付并更新 **`status`** / **`topology_gate_evidence`**。
5. **`workspace/contract_docs/`**：`qualification_submission.schema.json`、`qualification_bundle.schema.json`、`reasoning_input.schema.json`、`error_envelope.schema.json`、`error_codes.yaml`；**新增或修改错误码**须同步并记 **`workspace/decisions_log.md`**（D-POV-xx）。

## 1. 模块边界（输入 / 输出）

| 边界 | 说明 |
|------|------|
| **输入** | HTTP：`multipart/form-data`（`archive` zip）或 `application/json`（`SkillAuditRequest`）；可选 `optional_context`、`locale`。 |
| **输出** | HTTP 200（及团队约定的 422）：`{ "audit_result": ... }` **或** `{ "skill_error": ... }` **互斥**，形状对齐 `openapi` → `SkillAuditResponse`。 |
| **不拥有** | ETL/Reasoning **业务规则** 的修改（除非缺陷修复）；**不实现**完整 Skill 包、WeDrive 真机、**非必做** `POST /v1/submissions` 业务闭环。 |
| **拥有** | `src/specaudit/web/**`：路由、CORS、zip 解压、`qualification_submission` 构建、`resolve_payload`、组装 `reasoning_input`、调用 `extract_qualification_bundle` / `audit_from_reasoning_input`。 |

## 2. Definition of Done（DoD）

- [ ] **`POST /v1/audit/qualifications`**：`multipart` + `application/json` 双路径可用，行为符合 **`FASTAPI_IMPLEMENTATION_PLAN.md`** §1 目标表。
- [ ] **`GET /health`**（若 `openapi` 已定义）与契约一致。
- [ ] **CORS**：开发环境可本地前端联调（计划书 §8）。
- [ ] **错误分层**：与 **`GEMINI_HANDOFF.md`** / 计划书 §7 一致；**不得**同时返回 `audit_result` 与 `skill_error`。
- [ ] **测试**：`tests/web/`（或约定路径）含 **zip 集成测试**（计划书 G6）；`pytest tests/etl tests/reasoning` **仍通过**（回归）。
- [ ] **静态质量**：`ruff check`、`mypy`（若项目启用）通过。
- [ ] **文档**：更新 **`GEMINI_HANDOFF.md` §1「仓库现状」**（HTTP 已实现）；**`docs/api/README.md`** 若需增加启动命令则同步。

## 3. 质量门禁（与 `features.json` / 模板对齐）

| 门禁 | 策略 |
|------|------|
| **tests** | `tests/web/**` 新增用例通过；全量 `pytest tests` 或项目约定范围无回归失败。 |
| **lint / typecheck** | 与仓库 `quality_gates_baseline.commands_hint` 一致。 |
| **契约 / 文档** | HTTP 响应字段不超出 `openapi` + `error_envelope`；改码表走 `decisions_log`。 |
| **Topology Gate** | 按 `features.json` 与 **D-POV-008**：无引擎时 **占位 pass** 须说明依据（pytest/ruff/mypy），证据写入 `topology_gate_evidence`（若本 Feature 已登记）。 |

## 4. 执行步骤（建议顺序，与计划书 §10 一致）

1. 脚手架：`FastAPI` app、`GET /health`、CORS、`pyproject.toml` **`[web]`** 可选依赖。  
2. **`application/json`** 最小路径跑通（对照契约）。  
3. **`zip_import` + multipart`**：固定样例 zip（与 `workspace/data` 约定）→ submission → bundle → reasoning。  
4. 错误码与响应体、与 `openapi` 示例对齐。  
5. 集成测试 + 文档收尾。

## 5. 交付报告（简）

按项目 `enterprise-ai-workflow-template/prompts/feature-unit.prompt.md` 报告模板，且 **首行写 Feature ID：`{{FEATURE_ID}}`**，并额外列出：

- 启动命令（uvicorn 示例）
- 固定 zip 测试资产路径（`tests/` 或构建方式）
- `openapi.yaml` `info.version` 新版本号
- 是否已更新 `GEMINI_HANDOFF.md` §1

## 6. 风险与阻塞（须主动抛出）

- **Zip → submission** 映射不完整 → 仅 M1 硬编码路径时，须在报告与 `FASTAPI_IMPLEMENTATION_PLAN.md` 附录说明支持范围。  
- **422 vs 200 + skill_error** 若未与 Integrator 统一，须在 PR/报告中二选一并改 `openapi`。

---

## 给分发人 / Integrator

- 本任务 **1 Agent = 1 会话** 完成度最高；与 **F-SKL-*** 可并行，但 **合并前** 由 Integrator 核对 **`openapi`** 与 **CORS** 不冲突。  
- 完成后将 **`docs/api/`**（含 **`FASTAPI_IMPLEMENTATION_PLAN.md`**、本文件、**`GEMINI_HANDOFF.md`**）打包给前端 Agent。

---

**规范摘要**：实现细节以 **`docs/api/FASTAPI_IMPLEMENTATION_PLAN.md`** 为准；本文件负责 **边界、DoD、门禁与分发格式**（对齐 Architect 输出：模块拆分、门禁触发、可分发执行）。
