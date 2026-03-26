# F-ETL-001 — ETL 单执照 POV（`business_license` 抽取）

**Feature ID：** `F-ETL-001`  
**模块：** `etl`（`context_map.json` → `module_id: etl`）  
**契约基线：** `decisions_log.md` § D-POV-007（`CONTRACT_BASELINE_POV_2026-03-25`）

## 范围

本页仅描述 **营业执照单文件路径**：原始字节 + `kind` → `structured_license`（`business_license_schema.json`）或 **ETL 失败**（`error_envelope`）。**不**覆盖材料包 `qualification_bundle` 全量路径（见 **F-ETL-002**）。

## 程序入口（Python）

- **包：** `specaudit.etl`
- **主函数：** `extract_business_license(kind: str, payload: bytes, vlm: VlmExtractor | None = None) -> dict`
- **成功：** 返回对象满足 `workspace/contract_docs/business_license_schema.json`（须含 `document_type`、`extraction_confidence` 等）。
- **失败：** 返回 `workspace/contract_docs/error_envelope.schema.json` 形状（含 `code`、`message`；可选 `details`），**不**抛异常（便于编排层与 Reasoning 的 `etl_error` 分支对齐）。

## 媒体与 `kind`（与 `qualification_submission` 对齐）

- POV 实现将 `kind` 为 **`image`** 或 **`pdf_page`** 的负载解码为栅格图后交给 `VlmExtractor`。
- **`xlsx` / `other`** 等在单执照 POV 路径下会返回 **`ETL_UNSUPPORTED_MEDIA`**（见 `error_codes.yaml`）。
- 宿主侧材料包中的 `payload_ref`（URL/句柄/字节）解析为 `payload` **bytes** 由 **编排层 / F-SKL-*** 负责；本 Feature 仅消费已解析字节。

## ETL 错误码（须与 `error_codes.yaml` 一致）

| `code` | 说明 |
|--------|------|
| `ETL_EXTRACT_FAILED` | 抽取失败、VLM 拒绝、结果不满足 schema 等 |
| `ETL_UNSUPPORTED_MEDIA` | 不支持的 `kind` 或媒体类型 |
| `ETL_PAYLOAD_UNREADABLE` | 无法解码为有效图像等 |
| `ETL_VLM_TIMEOUT` | 模型超时/限流（`details.retryable` 可为 true，见实现） |

## 前端展示建议

- **成功：** 展示 `legal_name`、`unified_social_credit_code`、`valid_until`、`extraction_confidence`；低置信度时配合 `warnings` 提示人工复核。
- **失败：** 用 `message` 做运营可读；分支逻辑以 **`code`** 为准（`message` 不作为唯一分支依据，与 `error_codes` 约定一致）。

## 示例 JSON（仓库内）

- 成功（Stub 风格）：[`../examples/business_license.stub-F-ETL-001.json`](../examples/business_license.stub-F-ETL-001.json)
- 失败（超时）：[`../examples/etl_error.timeout-F-ETL-001.json`](../examples/etl_error.timeout-F-ETL-001.json)

## 引用契约文件

- `workspace/contract_docs/business_license_schema.json`
- `workspace/contract_docs/error_envelope.schema.json`
- `workspace/contract_docs/error_codes.yaml`
- `workspace/contract_docs/qualification-pipeline.yaml`（ETL 输出 `structured_license` / `etl_error`）

---

**未覆盖其他 Feature；合并由 Integrator 负责。**
