# 可直接复制：F-WEB-001 Agent 首条消息

将下方 **「——— 复制开始 ———」** 至 **「——— 复制结束 ———」** 之间的全文，粘贴到 Cursor / 其他 Agent 的**会话首条消息**。工作区根目录须为 **SpecAudit** 仓库。

---

## ——— 复制开始 ———

你现在是 **SpecAudit** 的 **Feature Unit**，本会话唯一任务是实现 **`F-WEB-001`**（`module_id: web`）：**FastAPI POV HTTP 层** —— 交付 **HTTP 服务 + 材料包 zip 导入 + 调用现有 `specaudit.etl` / `specaudit.reasoning`**。与 **`openclaw_skill`（F-SKL-*）** 解耦：不要在本会话完成 OpenClaw Skill 打包或企微 WeDrive 真机接入。

### 必读（按顺序打开并遵循）

1. **`docs/api/FASTAPI_IMPLEMENTATION_PLAN.md`** — 技术规范真源（目标 G1–G6、目录布局 `src/specaudit/web/`、zip→`qualification_submission`、错误分层、测试、实施顺序）。
2. **`docs/api/openapi.yaml`**、**`docs/api/GEMINI_HANDOFF.md`** 第 5 节、**`docs/api/frontend-integration.zh-CN.md`** 第 6 节 — 对外行为须一致；若改行为则 **bump `openapi` 的 `info.version`** 并同步相关文档。
3. **`workspace/features.json`** 中 **`F-WEB-001`** — 完成 DoD 后更新 **`status`**、**`topology_gate_evidence`**（D-POV-008 占位策略可接受，须写清依据）。
4. **`workspace/context_map.json`** 中 **`web`** 模块 — **owned paths**：`src/specaudit/web/**`、`tests/web/**`。
5. **`workspace/contract_docs/`** — 涉及 `qualification_submission`、`qualification_bundle`、`reasoning_input`、`error_envelope`、`error_codes`；**新增/改错误码**须同步 **`workspace/decisions_log.md`**。

### 必须实现

- **`POST /v1/audit/qualifications`**：支持 **`multipart/form-data`**（字段 **`archive`** = 材料包 `.zip`，可选 **`optional_context`** 为 JSON 字符串、**`locale`**）与 **`application/json`**（与 `SkillAuditRequest` 一致）。
- **`GET /health`**（与 `openapi` 一致，若已定义）。
- **CORS**：开发环境可供本地前端联调。
- 成功链路：zip 解压 → 构建 **`qualification_submission`** → **`extract_qualification_bundle`** → 组装 **`reasoning_input`** → **`audit_from_reasoning_input`** → 返回 **`{ "audit_result": ... }`**。
- 失败：**`audit_result` 与 `skill_error` 互斥**，分层规则见 **`GEMINI_HANDOFF.md`** 与计划书 §7。
- **`pyproject.toml`** 增加可选依赖组（如 **`[web]`**：fastapi、uvicorn、python-multipart）。
- **测试**：**`tests/web/`** 至少一条 **zip 集成测试**；**`pytest tests/etl tests/reasoning` 仍全部通过**。
- **静态检查**：`ruff check src tests`、`mypy src/specaudit`（与仓库现有一致）。
- **文档**：实现后更新 **`docs/api/GEMINI_HANDOFF.md` §1「仓库现状」**（标明 HTTP 已实现）；必要时更新 **`docs/api/README.md`** 启动说明。

### 禁止

- 不要修改 ETL/Reasoning **业务规则**（除非为对接 HTTP 的缺陷修复）。
- 不要实现 **`POST /v1/submissions`** 为必做闭环、不要实现完整 F-SKL Skill 包（见计划书非目标）。

### 交付前自检

对照 **`docs/api/FASTAPI_WEB_FEATURE_PROMPT.md`** §2 DoD 勾选；输出简短交付报告：**首行 `Feature ID: F-WEB-001`**，并含 uvicorn 启动命令、固定 zip 测试路径、`openapi` 新版本号、是否已更新 `GEMINI_HANDOFF` §1、`features.json` 中本 Feature 状态与 topology 证据摘要。

### 规范优先级

实现细节以 **`FASTAPI_IMPLEMENTATION_PLAN.md`** 为准；若有冲突，先对齐 **`openapi.yaml`** 与 **`contract_docs`**，再记 `decisions_log`。

## ——— 复制结束 ———

---

## 给分发人（勿发给执行 Agent）

- 单 Agent 单会话效果最佳。  
- 完成后将 **`docs/api/`** 打包给前端（含 **`GEMINI_HANDOFF.md`**）。
