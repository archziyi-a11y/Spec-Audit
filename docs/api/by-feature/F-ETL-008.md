# F-ETL-008 — 门禁缺件全景·执照期限与路由召回（ETL C 层）

## Summary

提升 **ETL C 层**对 **`business_license`** 的 **存在性** 与 **`structured` 字段完整度**，使 Reasoning 侧 `license_rules.audit_structured_license` 能稳定读到 **`valid_until`（营业期限）** 或 **与 `license_rules` 一致的无固定期限 / 长期语义**，从而减少味之轩等黄金包上 **`MISSING_VALID_UNTIL`** 类 **因「低召回」误判**。

**与 F-ETL-006**：F-ETL-006 侧重味之轩 M2「执照稳定」；本 Feature 在全景分期中为 **期2 专项**，可在 **Route / Extract / 结构化规范化** 上 **扩展** 006 的验收基线，**不替代** 006 已钉死的契约语义；冲突时以 **`decisions_log`** 为准。

**真源**：`workspace/docs/门禁缺件全景愿景-分期与Feature.md` §2 期2、§3 **F-ETL-008 DoD**；与全量计划 **M4** 对齐见 `workspace/docs/规则保底与LLM增召回-全量实施计划.md`。  
**Handoff**：`workspace/feature_unit_handoff/F-ETL-008.md`

## Contract

- `workspace/contract_docs/qualification_bundle.schema.json`：`extractions[]` 中 `document_type=business_license` 的 `structured` 形状（含 `valid_until` 或与 schema 一致的等价字段）。  
- 与 `src/specaudit/reasoning/license_rules.py` 解析口径一致（字段名、空值、长期执照表述）。

## Code anchors（典型改动面）

- `src/specaudit/etl/**`：`bundle.py` Route/Extract、`visual_routing`、执照专用 extract 路径（具体文件以 handoff 与 PR 为准）。  
- **不改** Reasoning 裁决语义；若需新 `warnings` / 溯源字段，走契约与 **D-xx**。

## 验收口径（§3 DoD）

- 约定黄金包（味之轩或 `decisions_log` 指定）在 **`inspect` 与 `POST /v1/audit/qualifications`** 链路上：`business_license.structured.valid_until` **非空**，或 **文档化的「无固定期限」语义** 与规则一致。  
- 保留或补充 **`tests/etl/**`** 与（如需要）黄金包对照记录。

## Tests

- `pytest tests/etl/**`（`features.json` 约定 scope）。  
- 建议：针对「执照路由命中 + `valid_until` 填入」的 **最小单元** 或 **夹具 bundle**，避免仅 E2E。

## Status

**done**（代码与单测；黄金包 E2E 见门禁全景 **§2.5**，建议在 **F-ETL-011** 主干上由 Integrator 重跑味之轩类包并归档 `valid_until` 非空率）。

## 交付记录（实现）

| 项 | 说明 |
|----|------|
| 期限规范化 | `validate_license.extract_valid_until_for_license_rules`、`finalize_business_license_structured`；执照云 OCR / VLM 成功路径在写入 `extraction_record` 前统一调用 |
| 云 OCR | `aliyun_ocr._coalesce_valid_period_from_inner`：合并 `validToDate`、`validPeriod`、嵌套块、`validFromDate`+`validToDate` 等 |
| Route | `route_strategy.json` / `route_strategy._DEFAULT_STRATEGY`：`yyzz`、`biz_license`、`工商`、`主体资质`；通用 OCR 文本含「营业期限」时倾向 `business_license` |
| 契约 | `qualification_bundle` 仍指向 `business_license_schema`；**未**改 `qualification_bundle.schema.json` 顶层 |
| 测试 | `pytest tests/etl`（含 `test_f_etl_008_valid_until.py`） |

### 验收命令

```bash
pytest tests/etl
ruff check src/specaudit/etl tests/etl
```

**decisions_log**：**D-ETL-008**。
