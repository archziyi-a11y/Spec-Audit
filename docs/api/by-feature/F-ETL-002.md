# F-ETL-002 — 材料包 ETL（`qualification_submission` → `qualification_bundle`）

**Feature ID：** `F-ETL-002`  
**模块：** `etl`（`context_map.json` → `module_id: etl`）  
**契约基线：** `decisions_log.md` § D-POV-007（`CONTRACT_BASELINE_POV_2026-03-25`）

## 范围

本页描述 **材料包级 ETL**：`qualification_submission` 经宿主解析 `payload_ref` 为字节后，由 ETL 产出 **`qualification_bundle`**（`extractions[]` 与 `files[]` 顺序对齐，每项为 **`extraction_record`**）。**不**替代 F-SKL-002 的 submission 构建与 WeDrive 前置错误；**不**覆盖 Reasoning 规则引擎（F-RSN-*）。

## 程序入口（Python）

- **包：** `specaudit.etl`
- **主函数：** `extract_qualification_bundle(submission: dict, *, resolve_payload: Callable[[dict], bytes | None], vlm: VlmExtractor | None = None) -> dict`
- **`submission`：** 须满足 `workspace/contract_docs/qualification_submission.schema.json`（调用方负责校验；本函数不做 JSON Schema 校验）。
- **`resolve_payload(file_entry)`：** 将单条 `files[]` 条目解析为 **bytes**；无法解析返回 **`None`**；解析异常视为不可读（映射 **`ETL_PAYLOAD_UNREADABLE`**）。**空字节**同样按不可读处理。
- **返回：** 满足 `qualification_bundle.schema.json`：`submission_id` + `extractions`（每项满足 `extraction_record.schema.json`）。

## `document_type` 与 `rule_catalog`

- `extraction_record.document_type` 枚举与 **`workspace/contract_docs/rule_catalog.yaml`** 中 `document_type_catalog.id`、**`extraction_record.schema.json`** 一致（如 `business_license`、`id_card`、`unknown` 等）。
- **`business_license` 成功：** `structured` 须满足 **`business_license_schema.json`**（与 F-ETL-001 单路径一致）。
- **单文件抽取失败：** `document_type` 为 **`unknown`**，`structured` 内含 **`etl_error`**（`error_envelope` 形状：`code` / `message` / 可选 `details`），**不得**伪造执照字段。
- **非执照类型（POV）：** 尚无专项 schema 时，`structured` 可为 **占位对象**（如含 `stub`、`extraction_confidence`、`pov_note`），供 Reasoning 接线；后续以契约迭代替换。

## 魔数与 `kind`（《计划书》§3.2）

- 实现按 **payload 魔数嗅探** 得到有效 `kind`（`image` / `pdf_page` / `xlsx` / …）；若与 `files[].kind` **不一致**，以嗅探结果参与解码，并在 **`warnings[]`**（若存在）中提示 `kind_mismatch`。
- 前端/编排层展示时：**勿**仅凭文件名扩展名推断格式；错误排查以 ETL `warnings` 与 `etl_error.details` 为准。

## 默认路由（无 `document_type_hint`）

- **`kind` 为 `image` 或 `pdf_page`：** 默认按 **`business_license`** 走 F-ETL-001 抽取链（与单执照 POV 合成 submission 对齐）。
- **其他 `kind`：** 无 hint 时产出 **占位 `unknown`**（见实现），不强行调用执照 VLM。

## ETL 错误码（与 `error_codes.yaml` 一致）

材料包内单文件失败时，错误落在 **`structured.etl_error.code`**（外层仍为 `extraction_record`）：

| `code` | 典型场景 |
|--------|----------|
| `ETL_PAYLOAD_UNREADABLE` | `resolve_payload` 为 None、空 payload、宿主异常 |
| `ETL_UNSUPPORTED_MEDIA` | `document_type_hint` 不在枚举内等 |
| `ETL_EXTRACT_FAILED` | VLM/校验失败等（复用单路径语义） |
| `ETL_VLM_TIMEOUT` | 超时/限流（`details.retryable` 可为 true） |

## 前端展示建议

- **列表：** 按 `file_id` 与 `extractions[]` 一一对应展示；成功行展示 `document_type` + 关键 `structured` 字段；失败行突出 **`etl_error.message`**，分支以 **`etl_error.code`** 为准。
- **占位行：** `stub: true` 时提示「POV 占位、规则审核可能受限」，避免与「真实结构化字段已齐」混淆。

## 示例 JSON（仓库内）

- 输入（最小材料包）：[`../examples/qualification_submission.min-F-ETL-002.json`](../examples/qualification_submission.min-F-ETL-002.json)
- 输出（示意）：[`../examples/qualification_bundle.sample-F-ETL-002.json`](../examples/qualification_bundle.sample-F-ETL-002.json)

## 引用契约文件

- `workspace/contract_docs/qualification_submission.schema.json`
- `workspace/contract_docs/qualification_bundle.schema.json`
- `workspace/contract_docs/extraction_record.schema.json`
- `workspace/contract_docs/business_license_schema.json`
- `workspace/contract_docs/rule_catalog.yaml`
- `workspace/contract_docs/error_envelope.schema.json`
- `workspace/contract_docs/error_codes.yaml`
- `workspace/contract_docs/qualification-pipeline.yaml`（ETL 段）

---

**未覆盖其他 Feature；合并由 Integrator 负责。**
