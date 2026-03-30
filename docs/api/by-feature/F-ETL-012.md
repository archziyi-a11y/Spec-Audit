# F-ETL-012 — 云 OCR 优先 + VLM 回退

## Summary

**M5**：执照等分支 **云 OCR 优先**，失败回退 **VLM**；缓存键含 **provider 与版本**；与 **`docs/api/VLM_INTEGRATION.zh-CN.md`** §7 对齐。与 **F-ETL-008** 在 Integrator 侧 **联调**；`features.json` 中 **`depends_on_features`** 以 **F-ETL-010、F-ETL-006** 为准（**不硬依赖 F-ETL-008**），见 **`workspace/docs/门禁缺件全景愿景-分期与Feature.md` §2.5**。

**真源**：`workspace/docs/规则保底与LLM增召回-全量实施计划.md` §3 **M5**、§4 **M5**。  
**Handoff**：`workspace/feature_unit_handoff/F-ETL-012.md`

## Contract

- `contract_docs/error_codes.yaml`（如新增 ETL 子阶段码）。  
- 缓存与可观测字段不破坏现有 `extraction_record` 真源语义。

## Code anchors

- `src/specaudit/etl/bundle.py` 及执照 extract 路径、云 OCR 适配层（以 PR 为准）。

## Tests

- `pytest tests/etl/**`。

## Status

**done**（实现：`bundle._extract_by_route` 执照/身份证/产权 **云 OCR 优先 + VLM 回退**；`ocr_cache` **namespace** = provider + `ocr-api20210707` + endpoint，可选 `SPECAUDIT_ALIYUN_OCR_CACHE_BUMP`；**`docs/api/VLM_INTEGRATION.zh-CN.md` §7.1** 已同步）。Integrator：**Topology Gate**、与 **F-ETL-008** 黄金包联调见 **`workspace/decisions_log.md` D-ETL-012**。

建议合并序（历史参考）：**F-ETL-010** → **F-ETL-011** →（并行 **F-ETL-008 / F-RSN-012**）→ **F-ETL-009** → **本 Feature** → **F-WEB-005**。
