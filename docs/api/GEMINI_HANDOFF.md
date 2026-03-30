# Gemini / 外部前端 Agent — 交接说明

本文档与 `openapi.yaml`、`frontend-integration.zh-CN.md`、`examples/`、`by-feature/` **一并打包**交付。更新演示约定时同步修改本节与 `frontend-integration.zh-CN.md` §6。

**前端小工具（技术栈、目录 `frontend/`、超时 ≥60s、CORS 端口）**：见 **`GEMINI_FRONTEND_PROMPT.md`**（含可复制首条消息）。**`frontend/` 增量能力**（批量串行、JSON 导出、`p0_gate` UI 等）见 **`frontend-integration.zh-CN.md` §6.8**。

## 1. 仓库现状（截至文档编写时的技术事实）

| 项 | 状态 |
|----|------|
| **`src/specaudit` HTTP 服务** | **已实现**：在 `src/specaudit/web/` 提供 FastAPI；已落地 `POST /v1/audit/qualifications` 与 `/health` 路由、CORS。 |
| **`openapi.yaml`** | **文档契约**；`servers` 已占位 `http://127.0.0.1:8000`，待真实服务绑定。 |
| **`openclaw_skill` 模块** | **代码仍占位**：`src/specaudit/openclaw_skill/__init__.py`；**文档已就绪**：`docs/api/by-feature/F-SKL-001.md`、`F-SKL-002.md` 与 `workspace/feature_unit_handoff/F-SKL-*.md`。 |
| **ETL + Reasoning** | **库形态可调用**（pytest / 脚本）；非 HTTP。 |
| **上传 / zip 审核** | **已在 `src/specaudit/web/` 实现**（zip 解压 + `qualification_submission` 构建 + 调用 ETL/Reasoning）；行为仍以 `openapi.yaml` 与 **§5** 契约为准。 |

## 2. 本阶段演示范围（Architect 已确认）

- **主路径**：**执照 / 材料包 → Reasoning → `audit_result`**（与 ETL、Reasoning 已文档化能力一致）。  
- **仅实现主路径 HTTP**：以 **`POST /v1/audit/qualifications`** 为对外审核入口；**不**把 **`POST /v1/submissions`** 或完整 Skill 编排作为本阶段必做功能（`openapi` 中可选路径可保留为「扩展/后续」）。  
- **F-SKL**：**Skill 代码**仍待 **F-SKL-001/002** 实现；**by-feature 文档**已提供 **`F-SKL-001.md` / `F-SKL-002.md`**（OpenClaw 表面、submission 构建与错误语义）。前端演示仍以 **HTTP 主路径**为准，**不要求**接 OpenClaw 真机。  
- **扩展路径**：可与主路径并存（例如折叠区展示 `skill_error` / submission 示例 JSON），**边界以本文档 + `frontend-integration.zh-CN.md` 为准**，不要求接真实 WeDrive 或完整 submission 构建链。

## 3. 打包清单（交给 Gemini 时包含）

- `docs/api/openapi.yaml`
- `docs/api/frontend-integration.zh-CN.md`（含 §6 演示定稿）
- **`docs/api/GEMINI_FRONTEND_PROMPT.md`**（**生成 `frontend/` 小工具时必附**）
- `docs/api/examples/*.json`
- `docs/api/by-feature/*.md`（含 `README.md`、**F-SKL-001/002** 规格摘要）
- 可选：`workspace/docs/计划书.md`、`workspace/contract_docs/`（仅当需要核对字段语义时）

## 4. 复制即用的禁令句（发给 Gemini 的首条约束）

> 严格按 `openapi.yaml`、`frontend-integration.zh-CN.md` 与 `by-feature/` 下已有说明实现请求与展示；**禁止**在 JSON 请求/响应中新增 **未出现在对应 schema / OpenAPI components** 中的字段。与 `workspace/contract_docs/` 冲突时以契约为准。

## 5. Architect 决策（POV「上手即用」小工具）

以下与 `frontend-integration.zh-CN.md` §6 一致；实现 **FastAPI 编排 + HTTP** 时以此为默认行为。

### 5.1 HTTP 步骤数：**单步**

- **推荐主路径**：**一次** `POST /v1/audit/qualifications`，`Content-Type: multipart/form-data`。  
- **表单字段**：至少包含 **`archive`**（**一个**材料包 **`.zip`**）；可选 **`optional_context`**（**JSON 字符串**，与 `optional_context_schema.json` 一致）、可选 **`locale`**。  
- **服务端**：接收 zip → 解压到临时目录 → 按约定映射为 `qualification_submission` / 内部文件引用 → 走 ETL → Reasoning → 返回 `audit_result` 或 **`skill_error`**。  
- **不做为本阶段必选项**：先 `POST /submission` 再审核的**两步**流程（留给扩展/大文件异步等场景）。  
- **展示效果**：单页「选 zip → 提交 → 等结果」，适合录屏与内部/投资演示。

### 5.2 压缩包内容与 `workspace/data`：**须对齐**

- **现阶段**：服务端**只保证**与仓库 **`workspace/data` 下已有样例包**（目录树、命名习惯）**一致**的 zip 能按文档化规则解析；**不**承诺任意 zip 均可审。  
- **仓库示例**：如 `workspace/data/汇通-刘毅-粮油-拼多多材料包/`（解压后含「01 企业及法人的基本信息」「02 交易信息」等分段；含 `.WeDrive` 占位时，实现按 `error_codes` / 契约映射为不可解析或 skill_error，见实现）。  
- **展示效果**：演示时使用**与上述同源打成的 zip**，成功路径**可复现**；格式不符时返回**明确错误**（见 5.3），避免静默乱解析。

### 5.3 解压失败 / 格式不对：**分层错误**

| 情形 | 响应形态 | 展示效果 |
|------|----------|----------|
| 非 multipart、缺 `archive`、体积超限、**非 zip / 损坏无法解压**、空压缩包 | **`skill_error`**（与 `audit_result` 互斥） | 整页/顶部 **请求级错误**，非业务 verdict |
| **解压成功**，但目录**不符合**约定、无法构建 `qualification_submission`、或 ETL 产生可解析失败 | 走管线：**`etl_error` → Reasoning** → **`audit_result`**（与 `qualification-pipeline.yaml` 一致） | **审核结果区**：多为 `needs_manual_review` 等，叙事为「已进入审核语义」 |
| 实现若需简化 UI，可将「解压后结构不合法」也映射为 **`skill_error`**，须在 `error_codes` 与本文档注明，避免与 ETL 语义混用。 | | |

### 5.4 `application/json` 路径（与 Skill 表面对齐）

- 仍支持 **`application/json`** + `documents[]` + `payload_ref`（与 `openclaw_skill_surface` 同构），供 **非 zip**、或 **已实现分步上传引用** 的客户端。  
- **小工具**优先 **multipart + `archive`**。

## 6. Base URL、超时与重试（POV）

- **Base URL**：与 `openapi.yaml` → `servers` 一致，当前占位 **`http://127.0.0.1:8000`**（端口以实际服务为准）。  
- **超时 / 重试**：资质 + VLM/ETL 可能较慢；建议 UI **≥ 60s** 超时提示，可重试；精确值以实现为准。

## 7. 后续

**HTTP（F-WEB-001）**：已在 `src/specaudit/web/` 落地；细节以 `openapi` 与 **`FASTAPI_IMPLEMENTATION_PLAN.md`** 为准。

**前端**：按 **`GEMINI_FRONTEND_PROMPT.md`** 在 **`frontend/`** 生成小工具；联调时注意 **CORS 端口**（与 `src/specaudit/web/app.py` `allow_origins` 一致）与 **请求超时**（≥60s；大 zip 见 **`frontend-integration.zh-CN.md` §6.6～§6.8**）。
