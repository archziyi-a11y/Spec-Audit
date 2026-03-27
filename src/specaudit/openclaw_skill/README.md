# openclaw_skill（OpenClaw / Skill 层）

## 材料包目录约定

- 根目录下为待审核文件树；**不含**顶层 `archive.zip`（由 `unpack_zip_to_submission` 写入的临时文件仅用于解压，不参与列举）。
- 跳过 `__MACOSX/`、`archive.zip`。
- **`.wedrive`**：企业微信/WeDrive 外链占位文件；宿主无法解析为字节时，Skill 侧不在 submission 中伪造内容，`resolve_payload` 返回 `None`，ETL 产出 **`ETL_PAYLOAD_UNREADABLE`**（与 `error_codes.yaml` 一致）。
- 路径与扩展名用于 **`document_type_hint`** / **`kind`** 启发式（与 `qualification_submission.schema.json` 及 ETL `effective_kind` 一致）。

## `skill_error` 码 ↔ 场景（摘录）

| 场景 | 建议 `code`（见 `workspace/contract_docs/error_codes.yaml`） |
|------|------|
| 目录/zip 无有效文件、或 zip 非法/过大/空 | `SKL_INVALID_REQUEST` |
| 编排/未预期异常 | `SKL_INTERNAL` |
| 仅 `.WeDrive` 占位且宿主无法解析 | `SKL_WEDRIVE_STUB_UNRESOLVED`（可选前置）或进入 ETL 后 `ETL_PAYLOAD_UNREADABLE` |
| `payload_ref` 无法解析为可读字节（ETL 侧） | `ETL_PAYLOAD_UNREADABLE` |

完整码表以 **`workspace/contract_docs/error_codes.yaml`** 为准。

## 公共 API

- **`audit_agent_qualifications(documents=..., locale=..., optional_context=...)`** — Skill 主入口；内部调用 `extract_qualification_bundle` + `audit_from_reasoning_input`，与 `POST /v1/audit/qualifications` 的 **JSON 路径**同源（D-POV-011）。返回 `{"audit_result": ...}` 或 `{"skill_error": ...}`，互斥。
- **`submission_from_directory(root)`** → `{ submission_id, files?, supplier_label? }` + `resolve_payload`
- **`unpack_zip_to_submission(zip_bytes, extracted_root)`** — 与 HTTP `F-WEB-001` zip 路径语义对齐
- **`skill_error(code, message, details?)`** — 与 `specaudit.web.models.skill_error` 同形

## 依赖

- 构建：`specaudit.etl.extract_qualification_bundle` 消费上述 submission；勿在 Skill 层重复实现 bundle。
