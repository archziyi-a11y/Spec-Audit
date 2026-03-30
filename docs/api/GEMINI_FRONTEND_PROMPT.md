# Gemini / 外部前端 — 小工具实现提示词（复制即用）

与 **`GEMINI_HANDOFF.md`**、**`openapi.yaml`**、**`frontend-integration.zh-CN.md`** 一并交给前端 Agent。本文锁定 **技术栈、目录、超时、CORS 与请求形状**，避免生成物散乱、联调成本过高。

---

## 1. 固定约定（分发人勿改语义，可改端口）

| 项 | 约定 |
|----|------|
| **代码位置** | 仓库根下 **`frontend/`** 目录（单一路径；勿在根目录散落多份 HTML/多框架）。 |
| **推荐技术栈** | **Vite + React + TypeScript**（便于表单、loading、错误分区）。若必须用单文件 HTML，仍放在 `frontend/` 下并说明限制。 |
| **API Base URL** | 开发默认 **`http://127.0.0.1:8000`**（与 `openapi.yaml` → `servers` 一致）。可用环境变量 `VITE_API_BASE` / `import.meta.env.VITE_API_BASE` 覆盖。 |
| **HTTP 超时** | 审核请求（multipart）**至少 ≥ 60000 ms（60s）**；大 zip 建议 **600000 ms（10 min）** 量级，与仓库 `frontend/` 及 `frontend-integration.zh-CN.md` §6.6 一致。勿默认 30s。 |
| **CORS** | 后端 `src/specaudit/web/app.py` 已对 **`http://127.0.0.1:3000`**、**`http://localhost:3000`**、**`http://127.0.0.1:5173`**、**`http://localhost:5173`** 放行。请 **优先使用上述端口之一** 启动 dev server；若用其他端口，须在 **`app.py` `allow_origins`** 中追加并重启后端。 |
| **主路径请求** | `POST /v1/audit/qualifications`，**`multipart/form-data`**：`archive` = 用户选择的 `.zip` 文件；可选字段 **`optional_context`** = **字符串**，内容为 **JSON**（与 `optional_context_schema.json` 一致，例如 `audit_as_of_date`、`four_flows_strictness`）；可选 **`locale`**。 |
| **四流核验（客户可读）** | 文案与三档效果见 **`docs/api/frontend-four-flows.zh-CN.md`**；仓库内 `frontend/` 已用下拉映射 `four_flows_strictness`，勿要求用户手写 `strict/lenient/observe`。 |

---

## 2. UI 与数据契约

- **响应**：`audit_result` 与 **`skill_error` 互斥**（见 `openapi` `SkillAuditResponse`）。先判断是否存在 `skill_error`，再渲染 `audit_result`。  
- **展示字段**：遵循 **`frontend-integration.zh-CN.md`** §2、§3、`examples/*.json`。  
- **禁令**：不在请求/响应中发明 **OpenAPI / schema 未声明** 的字段（同 **`GEMINI_HANDOFF.md` §4**）。

---

## 3. 预期与迭代

- **第一轮目标**：可选 zip、可选上下文表单、提交、loading、结果区（成功 / `skill_error`）、错误信息可读。  
- **不必**一次完美：常见需第二轮打磨（`optional_context` 序列化、边界错误文案、loading 状态）。以 **一轮可用 + 一轮打磨** 为预期。
- **仓库现状（2026-03-30）**：`frontend/` 已含 **`audit_depth`（p0_gate / p1_full）**、**请求耗时展示**、**多 zip 串行批量**、**单次/批量 JSON 导出**（见 **`frontend-integration.zh-CN.md` §6.8**）。新增前端能力时请同步更新该节。

---

## 4. 本地联调（给人与 Agent）

1. 终端 A：启动 API（示例）`uvicorn specaudit.web.app:app --reload --host 127.0.0.1 --port 8000`  
2. 终端 B：`cd frontend && npm install && npm run dev`（端口选 **3000 或 5173** 以便 CORS 命中）。  
3. 用与 `workspace/data` 约定一致的 zip 测主路径。

---

## ——— 复制给 Gemini 的首条消息（节选，可整段粘贴）———

你是前端实现 Agent。请在仓库根目录创建并仅维护 **`frontend/`**（**Vite + React + TypeScript**），实现 **资质审核工具**：

- 调用 **`POST http://127.0.0.1:8000/v1/audit/qualifications`**（开发环境；Base URL 用环境变量可配置）。
- 主路径：**`multipart/form-data`**：字段 **`archive`** = 用户选择的 zip；**`optional_context`** 为 **JSON 字符串**（可选）；**`locale`** 可选。
- HTTP 客户端超时 **≥ 60000 ms**（大材料包建议 **600000 ms** 或与仓库 `frontend/` 一致）。
- 解析响应：**仅** `audit_result` 或 **`skill_error`** 之一；UI 分区展示，遵循 **`docs/api/frontend-integration.zh-CN.md`** 与 **`docs/api/openapi.yaml`**。
- 禁止新增 schema/OpenAPI 未声明字段。

必读：`docs/api/GEMINI_HANDOFF.md`、`docs/api/openapi.yaml`、`docs/api/frontend-integration.zh-CN.md` §6。

## ——— 复制结束 ———
