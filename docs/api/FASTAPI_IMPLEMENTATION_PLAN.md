# FastAPI 落地计划书

**单独 Agent 执行时请同时下发**：[`FASTAPI_WEB_FEATURE_PROMPT.md`](FASTAPI_WEB_FEATURE_PROMPT.md)（功能模块级任务：边界、DoD、门禁、交付报告；本文档为技术规范真源）。

本文档描述 **POV 小工具** HTTP 层的实现范围与验收标准，须与下列文件 **同步维护、保持一致**：

- `docs/api/openapi.yaml`（`info.version` 随行为变更 bump）
- `docs/api/GEMINI_HANDOFF.md` §5（Architect 决策：单步 zip、`workspace/data` 对齐、错误分层）
- `docs/api/frontend-integration.zh-CN.md` §6

---

## 1. 目标（可验收）

| 编号 | 目标 |
|------|------|
| G1 | 提供 **`POST /v1/audit/qualifications`**，支持 **`multipart/form-data`**：`archive`（材料包 `.zip`）+ 可选 `optional_context`（JSON 字符串）+ 可选 `locale`。 |
| G2 | 同端点支持 **`application/json`**（与 `SkillAuditRequest` / `openclaw_skill_surface` 同构），用于非 zip 客户端与自动化测试。 |
| G3 | 成功路径：zip 解压 → 构建 **`qualification_submission`** → **`extract_qualification_bundle`** → 组装 **`reasoning_input`** → **`audit_from_reasoning_input`** → 响应 **`{ "audit_result": ... }`**。 |
| G4 | 失败路径：按 `GEMINI_HANDOFF.md` 分层返回 **`skill_error`** 或 **`audit_result`**（含 ETL→Reasoning 语义），与 `docs/api/examples` 及 `error_codes.yaml` 一致。 |
| G5 | 开发环境下为浏览器前端配置 **CORS**（见 §8）。 |
| G6 | 至少一条 **自动化集成测试**（`httpx`/`TestClient`）：对 **固定样例 zip**（与 `workspace/data` 约定一致）断言 HTTP 200 且响应 JSON 可校验。 |

---

## 2. 非目标（本阶段不做）

- **两步**流程（先 `submission_id` 再审核）；**必做** `POST /v1/submissions`（`openapi` 中保留为可选/后续）。
- 完整 **OpenClaw Skill 包**、企微 **WeDrive** 真机解析（`.WeDrive` 占位按契约映射即可）。
- 生产级认证、限流、审计日志（POV 可仅文档说明）。

---

## 3. 依赖与运行

建议在 `pyproject.toml` 增加可选依赖组，例如 **`[web]`**：

| 包 | 用途 |
|----|------|
| `fastapi` | HTTP 路由、依赖注入、OpenAPI 生成（可与手写 `docs/api/openapi.yaml` 对照） |
| `uvicorn[standard]` | ASGI 服务 |
| `python-multipart` | `multipart/form-data` 解析 |

开发启动示例：`uvicorn specaudit.web.app:app --reload --host 127.0.0.1 --port 8000`（**模块路径以实现为准**，见 §4）。

---

## 4. 建议代码布局（可实现后微调）

```
src/specaudit/web/
  __init__.py          # 可选：导出 app
  app.py               # FastAPI 实例、CORS、挂载路由
  routes/
    audit.py           # POST /v1/audit/qualifications
  deps.py              # 可选：共享依赖
  zip_import.py        # zip 解压、临时目录、→ qualification_submission 映射
```

- **原则**：HTTP 层 **薄**；业务逻辑继续调用现有 **`specaudit.etl`** / **`specaudit.reasoning`** 公共 API，避免在路由内复制规则。

---

## 5. 路由与库函数映射

| 契约（`openapi.yaml`） | 实现要点 | 调用的库 |
|--------------------------|----------|----------|
| `POST /v1/audit/qualifications` + `multipart` | 读 `archive` 字节 → 解压 → 映射 submission | `zip_import`（自建）→ `extract_qualification_bundle` |
| 同上 + `application/json` | 解析 `documents` / `optional_context`；若仅 `payload_ref` 需先 `resolve_payload`（与现有 ETL 一致） | `extract_business_license` 或先组 submission 再走 bundle |
| 响应 `200` + `SkillAuditResponse` | `audit_result` 与 `skill_error` **互斥** | 序列化 dict 与 `openapi` 组件一致 |

**Reasoning 唯一推荐入口**（材料包主路径）：

```text
audit_from_reasoning_input(
  {"qualification_bundle": <dict>, "optional_context": <dict|omit>},
  audit_id=..., checked_at=...
)
```

其中 `<dict>` 为符合 `qualification_bundle.schema.json` 的对象（由 `extract_qualification_bundle` 返回的字典经校验/兼容处理）。

**ETL**：

- `extract_qualification_bundle(submission, resolve_payload=..., vlm=...)`  
  `resolve_payload` 须能根据 `files[].payload_ref` 解析出字节（解压目录内路径 → 打开文件）。

---

## 6. Zip → `qualification_submission`（关键设计）

**现状**：`extract_qualification_bundle` 需要 **`qualification_submission`**（`submission_id`、`files[]` 含 `file_id`、`kind`、`payload_ref` 等），见 `contract_docs/qualification_submission.schema.json`。

**缺口**：仓库 **尚无**「文件夹树 → submission」的通用实现，需在 **`zip_import.py`**（或同职责模块）中 **显式实现 POV 规则**：

1. 将 zip 解压到 **临时目录**（`tempfile.TemporaryDirectory` 或等价，请求结束清理）。  
2. **遍历规则**：与 `GEMINI_HANDOFF` 一致，**仅支持**与 **`workspace/data`** 下样例（如 `汇通-刘毅-粮油-拼多多材料包/`）**同构**的目录树；生成 `files[]` 列表，`payload_ref` 指向解压后的 **相对路径或 `file://` 约定**，由 `resolve_payload` 读盘。  
3. **`submission_id`**：POV 可用 **UUID4** 每次请求新生成。  
4. **`kind`** / **`document_type_hint`**：按 `specaudit.etl` 现有嗅探与 `DOCUMENT_TYPE_IDS` 策略赋值（与测试夹具对齐）。  
5. **`.WeDrive` 占位**：无法解析字节时，`resolve_payload` 返回 `None`，bundle 内映射为 `ETL_PAYLOAD_UNREADABLE` 等（与 `bundle.py` 一致），最终进入 Reasoning 或 `audit_result`。

**里程碑建议**：

- **M1**：仅支持 **单一根目录名**、与某一 `workspace/data` 样例 **1:1** 对齐的 zip（硬编码或 YAML 配置映射表）。  
- **M2**：再抽象为可配置映射（仍不承诺「任意 zip」）。

---

## 7. 错误分层与 HTTP 状态

与 `GEMINI_HANDOFF.md` §5.3、`frontend-integration.zh-CN.md` §6.5 一致：

| 情形 | HTTP | 响应体 |
|------|------|--------|
| 非 multipart、缺 `archive`、非 zip/损坏/空包、超过大小限制 | **200** 或 **422**（团队二选一，但须在 `openapi` 与实现中统一） | **`{ "skill_error": { "code", "message", ... } }`** |
| 解压成功但无法构建 submission / 目录不符 | 同上 | **`skill_error`**（推荐 `SKL_INVALID_REQUEST` 或专用码，**须**记入 `error_codes.yaml` + `decisions_log`）或按管线走 `audit_result`（若选后者须全链路说明） |
| ETL/Reasoning 业务结果 | **200** | **`{ "audit_result": ... }`**（含 `etl_error` 映射结果） |

**注意**：若 OpenAPI 将成功与 `skill_error` 均放在 200，前端依赖 `GEMINI_HANDOFF` 的互斥语义即可；若对 422 返回 `ErrorEnvelope`，须与 `openapi` 中 `422` 定义一致。

---

## 8. CORS 与本地演示

- **开发**：允许 `http://127.0.0.1:<前端端口>`、`http://localhost:<端口>`，方法含 `POST`，头含 `Content-Type`（multipart）。  
- **生产**：收紧 origin；本计划不展开。

---

## 9. 测试策略

| 类型 | 内容 |
|------|------|
| 单元 | `zip_import`：对 `workspace/data` **打 zip** 或由 `tests/` 固定夹具 zip，断言生成的 `qualification_submission` 形状。 |
| 集成 | `TestClient`：`POST` multipart → 断言 200、`audit_result` 或预期 `skill_error`；**不**依赖外网。 |
| 回归 | `pytest tests/etl tests/reasoning` 保持通过；新增测试放在 `tests/web/`（或 `tests/integration/`）。 |

---

## 10. 实施顺序（建议）

1. **脚手架**：`FastAPI` app、`GET /health`（与 `openapi` 一致）、CORS。  
2. **JSON 路径**：最小 `application/json` 请求 → 已有单文件/inline 路径跑通（便于对照契约）。  
3. **`zip_import` + multipart**：固定样例 zip → submission → bundle → reasoning。  
4. **错误码与响应**：对齐 `skill_error` / `audit_result`，更新 `openapi` 示例若有偏差。  
5. **集成测试 + README**：根目录或 `docs/api/README` 增加「如何启动 API + 跑测试」。  
6. **交付 Gemini**：打包 `docs/api/`（含本文档与 `GEMINI_HANDOFF.md`），前端按 `frontend-integration` 联调。

---

## 11. 交付前自检（Integrator / Owner）

- [ ] `openapi.yaml` `servers` 与本地启动一致  
- [ ] `GEMINI_HANDOFF.md` §1「仓库现状」表更新为「HTTP 已实现」并指向版本/commit  
- [ ] 固定 zip 验收用例路径写在 `tests/` 或本文档附录  
- [ ] `decisions_log.md`：若新增 error code 或行为变更，追加 D-POV-xx  

---

## 12. 与「Gemini 写前端」的衔接

前端开发须同时满足：**`openapi.yaml`**、**`frontend-integration.zh-CN.md`**、**`GEMINI_HANDOFF.md` §4 禁令句**。  
本计划 **G5/G6** 完成后，即可在本地 **真服务 + 真 zip** 下联调；若仅后端未完成，前端只能 Mock，不宜作为投资演示终态。
