# 前端集成说明（模板 — Feature Unit 须补全）

> 与 `openapi.yaml` 一并交给外部前端 Agent。业务真源：`workspace/docs/计划书.md`；契约：`workspace/contract_docs/`。

## 1. 用户任务流（POV 小工具）

**主路径（推荐）**：与 **`GEMINI_HANDOFF.md`** 一致。

1. 用户选择 **一个材料包压缩包（`.zip`）**（内容应与 `workspace/data` 下样例包结构一致，便于联调）。
2. （可选）填写 **审核基准日**、**渠道**、**四流严格度** — 对应 multipart 字段 **`optional_context`**（JSON 字符串）或 JSON 请求体中的同名对象（见 `optional_context_schema.json`）。
3. 点击「提交审核」→ **`POST /v1/audit/qualifications`**，`multipart/form-data`，字段 **`archive`** = zip 文件。
4. 展示结果：
   - 若响应体含 **`audit_result`**：展示结论与明细（见下节）。
   - 若响应体含 **`skill_error`**：展示错误码与 `message`（**上传/解压/请求级**失败，**非**业务 verdict）。

**备选路径**：`application/json` + `documents[]` + `payload_ref`（与 OpenClaw skill 表面对齐），用于非 zip 或分步引用场景；**小工具演示**以 zip 单步为主。

## 2. 结果展示建议（与 `audit_result` 对齐）

| 字段 | UI 建议 |
|------|---------|
| `verdict` | `pass` / `fail` / `needs_manual_review` 需三种视觉区分（颜色/图标/文案）。 |
| `summary_for_operator` | 主摘要区，优先展示（可同步运营/企微口径）。 |
| `rule_violations[]` | 表格：`rule_id`、`message`、`severity`（error/warning/info）。`rule_id` 与 `rule_catalog.yaml` / 计划书 §3.2.1 对应。 |
| `hard_missing[]` | 列表：`code`、`message`、`field`、`details`（缺件/不可解析）。 |
| `evidence_refs` | 可选：链接或 trace id；POV 无外链时可折叠。 |
| `audit_id` / `checked_at` | 页脚或详情区，便于工单追溯。 |

## 3. 错误与 `skill_error`

- **业务不通过**：通常仍走 **`audit_result.verdict=fail`** 或 `needs_manual_review`，**不要**与 `skill_error` 混淆。
- **`skill_error`**：请求不合法、负载不可解析、编排失败等；`code` 见 `error_codes.yaml`（如 `SKL_INVALID_REQUEST`、`SKL_WEDRIVE_STUB_UNRESOLVED`、`ETL_PAYLOAD_UNREADABLE`）。
- 用户可见文案：优先展示 `message`；`details` 可折叠给技术支持。

## 4. 请求体约定（HTTP 演示）

- `documents[].kind`：`image` | `pdf_page`（与 `openclaw_skill_surface` 一致）。
- `documents[].payload_ref`：POV 实现须固定一种策略（例如：multipart 上传后由服务端生成 `file_id:` 引用，或 base64 data URL）。**Feature Unit 须在定稿文档中写死一种。**
- `optional_context.four_flows_strictness`：`strict` | `lenient` | `observe`。缺省为 **`strict`**。与 **`PLAN-3.2.1-3.1`**（四流合一）联动：strict 缺流多为 **error**（易致 `verdict=fail`）；lenient 为 **warning**；observe 为 **info**（不自动否决，但仍可能 `needs_manual_review`）。详见 `decisions_log` **D-POV-010** 与 `docs/api/by-feature/F-RSN-002.md`。

## 5. 非目标（POV）

- 不强制实现登录/权限（若公网部署须另加网关）。
- 不保证与 OpenClaw/企微 UI 一致；以 **HTTP + 本说明** 为准。

## 6. POV 演示定稿（Architect / Integrator）

> 交接给 Gemini 时同时阅读 **`docs/api/GEMINI_HANDOFF.md`**（打包清单、禁令句、仓库现状、策略 B 说明）。

### 6.1 Base URL

- **POV 默认**：`http://127.0.0.1:8000`（与 `openapi.yaml` → `servers` 一致；真实部署时替换域名/端口并同步 openapi）。

### 6.2 主路径范围

- **本阶段必做**：用户本机选择 **材料包 `.zip`** → **单步** `POST /v1/audit/qualifications`（`multipart/form-data`，字段 **`archive`**），展示 **`audit_result`** 或 **`skill_error`**。  
- **本阶段不做必选项**：先提交 `submission_id` 再审核的**两步**、`POST /v1/submissions`（必做）、完整 Skill 编排、WeDrive 真实接入；若 UI 需要，可放在**次要折叠区**仅展示 `examples/` 中的示例 JSON。  
- **F-SKL 文档**：`by-feature/F-SKL-*.md` 可缺省，不阻塞本阶段演示（见 `GEMINI_HANDOFF.md`）。

### 6.3 压缩包与 `workspace/data`（Architect 决策）

- **须与仓库样例对齐**：zip 解压后的目录/命名应与 **`workspace/data`** 下已有材料包（如 `汇通-刘毅-粮油-拼多多材料包/` 等）**同一套约定**；服务端**仅保证**按该约定解析，**不**承诺任意 zip 均可审。  
- **展示效果**：演示用**固定样例打成的 zip** 可稳定复现成功路径；不符时给出**明确错误**（见 6.5）。

### 6.4 `payload_ref` 与 JSON 路径（备选）

- **JSON 请求体**（`application/json`）：仍使用 **`documents[].payload_ref`**（由服务端预上传返回或 `inline://` 等），与 `openclaw_skill_surface` 一致。  
- **浏览器**不得依赖读取本机绝对盘符路径；材料包演示以 **§6.2 zip 单步** 为主。

### 6.5 错误分层（Architect 决策）

| 情形 | 响应 | UI 建议 |
|------|------|---------|
| 非 multipart、缺 `archive`、非 zip/损坏/空包、超限等 | **`skill_error`** | 整页或顶部错误区，**非** verdict |
| 解压成功但**结构不符**约定、或 ETL 可解析失败 | **`etl_error` → Reasoning → `audit_result`**（管线约定） | 审核结果区 |
| 实现若将「结构不符」改为 `skill_error`，须与 `error_codes` 一致并见 `GEMINI_HANDOFF.md` | | |

### 6.6 超时与重试

- 建议 UI 请求超时 **≥ 60 秒**（VLM/ETL 可能较慢）；可提示用户重试；精确值以运行环境为准。
- **大材料包**：仓库内 `frontend/` 将单次与批量每包请求超时设为 **600 秒（10 分钟）** 量级，与 CLI/`httpx` 长作业对齐；若缩短超时，须在联调说明中写明。

### 6.7 核对清单

- [x] Base URL（POV：`http://127.0.0.1:8000`，见 openapi `servers`）
- [x] **主路径**：**单步** `multipart` + 字段 **`archive`**（`.zip`），见 `openapi.yaml`
- [x] **材料包格式**：与 **`workspace/data`** 样例一致（见 §6.3）
- [x] **错误**：`skill_error` vs `audit_result`（含 ETL 语义），见 §6.5
- [x] 超时：**建议 ≥ 60s** 量级的用户提示（大 zip 见 §6.6 补充）
- [x] **可选**：批量串行、JSON 导出、`audit_depth` 粗筛 UI（见 §6.8）

### 6.8 仓库内 `frontend/` 能力登记（2026-03-30）

以下在 **不修改 OpenAPI 语义** 的前提下增强 POV 小工具；分发前端 Agent 时与 §1～§3 一并阅读。**面向客户/业务方的平实说明**（审核深度、四流严格/宽松/仅记录、基准日等）：**`frontend/README.zh-CN.md`**。

| 能力 | 说明 |
|------|------|
| **审核深度** | 下拉映射 `optional_context.audit_depth`：`p1_full`（默认）/ `p0_gate`（仅门禁，不跑 Reasoning 阶段 2 全量规则；ETL 仍全量）。页内有可读说明与外链帮助页。 |
| **单次耗时** | 展示本轮请求耗时（含上传、ETL、推理），便于与 `p0_gate` / `p1_full` 对照。 |
| **批量串行** | 第二个文件框 **多选 `.zip`** → **按顺序**逐个 `POST`（每包同一套 `optional_context`）。**无服务端队列**：关闭页签即丢失进度。 |
| **导出 JSON** | 单次成功：`audit_result` 可下载；单次 `skill_error` 可下载。批量：每行 **JSON** 下载该包完整响应体；全部完成后 **合并报告**（`export_kind: specaudit-batch-audit-report`，含 `items[]` 与 `audit_depth` 等元数据）。导出文件为 UTF-8 JSON，**非** OpenAPI 响应原样包装时带 `export_kind` / `file_name` / `duration_ms` 等归档字段。 |

**辅助脚本（非前端）**：`scripts/post_audit_zip_http.py` 用于对已启动的 `serve_web` 做 multipart 烟测；`scripts/inspect_bundle_from_zip.py` 落盘须用 **`--out`** 写 UTF-8，见 **`workspace/decisions_log.md` D-OPS-001**。
