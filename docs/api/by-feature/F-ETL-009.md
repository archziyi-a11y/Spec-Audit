# F-ETL-009 — 门禁缺件全景·ETL 错误多映射（Reasoning D 层）

## Summary

扩展 **`map_etl_error_to_audit_result`**：在 ETL 失败（`ErrorEnvelope`）分支下，避免叙事上「**仅一条**代表性 `hard_missing`（如 `ILLEGIBLE_SCAN`）」与 **`workspace/docs/门禁缺件全景愿景-分期与Feature.md`** 中 **D 层「列全」**叙事一致。交付物为至少一种 **`ETL_*` 码路径**上 **`hard_missing.length > 1`**，或 **可文档化、可机器消费的 `details` 列表**（与 OpenAPI / schema 无歧义）。

**真源**：`workspace/docs/门禁缺件全景愿景-分期与Feature.md` §2 期3、§3 **F-ETL-009 DoD**。  
**Handoff**：`workspace/feature_unit_handoff/F-ETL-009.md`

## Contract

- `workspace/contract_docs/error_codes.yaml`：`ETL_*` 码表与语义。  
- `workspace/contract_docs/audit_result_schema.json`：`AuditResult.hard_missing[]`、`details` 对象形态；若引入 **数组型** `details` 或 **多条款** 约定，须同步 schema 与 **`docs/api/openapi.yaml`**（Integrator 合并）。

## Code anchors（当前行为）

- `src/specaudit/reasoning/etl_error_mapping.py` — `map_etl_error_to_audit_result`：多数分支返回 **单元素** `hard_missing`（例如 `ETL_EXTRACT_FAILED` → `ILLEGIBLE_SCAN`），`details` 为单 dict。  
- `src/specaudit/reasoning/audit.py`：ETL 失败时调用上述映射。

## 设计约束

- **不伪造**业务成功字段；多条款须来自 **已发生的 ETL 诊断**（多文件、多阶段、或 `envelope.details` 中已有结构）。  
- **向后兼容**：现有单条映射路径保持可用或显式 **版本/策略** 在 `decisions_log` 说明。

## Tests

- `tests/reasoning/**` 或 `tests/web/**`（`features.json` 已列）；至少覆盖 **选定 ETL 码** 下 **多条 `hard_missing`** 或 **结构化 `details`** 的断言。  
- 契约校验：变更 schema 后跑仓库既有 JSON Schema 检查（若有）。

## API / 文档

- Integrator：`openapi.yaml` 中 `AuditResult` / 错误响应描述与 **实现一致**。  
- 本文件保留 **示例 JSON** 路径占位（可选）：`docs/api/examples/audit_result.etl-multi-F-ETL-009.json`（命名自定，合并时引用）。

## 实现要点（选用路径）

- **`ETL_EXTRACT_FAILED` / `ETL_VLM_TIMEOUT` / `ETL_PAYLOAD_UNREADABLE` / 未知 `ETL_*`**：当 **`etl_error.details.etl_per_file_errors`** 含 **≥2** 条有效子诊断时，映射为 **`len(hard_missing) >= 2`**；否则保持单条映射（与 **D-ETL-009** 一致）。
- **代码锚点**：`src/specaudit/reasoning/etl_error_mapping.py` — `_expand_hard_missing_from_etl_per_file_errors`、`map_etl_error_to_audit_result`。

## 示例（reasoning_input → 多条 hard_missing）

见 **`tests/reasoning/test_f_etl_009.py`** 中 `test_etl_extract_failed_multi_hard_missing_from_details`。

## Status

**done**（实现与 `tests/reasoning/test_f_etl_009.py`、契约与 **D-ETL-009** 已对齐）。合并前仍建议按门禁全景 **§2.5** 在稳定 Route/Extract 主干上回归。
