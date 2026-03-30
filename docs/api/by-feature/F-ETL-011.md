# F-ETL-011 — 多候选 + 窄域重排

## Summary

**M3**：Route 层 **`route_candidate_rules`**（路径片段、文件名关键词、同目录邻文件 `document_type_hint` 加权）生成 **分类器 allowlist**；**OpenAI 兼容分类器** 提示词与 **`classifier_json.coerce_classifier_json`** 双重约束在 **`DOCUMENT_TYPE_IDS`** 内；非法输出 **不静默采纳**。与 **`merge_target_type_with_visual_route`** 的合成顺序见 **`decisions_log` D-ETL-011**。

**真源**：`workspace/docs/规则保底与LLM增召回-全量实施计划.md` §3 **M3**、§4 **M3 — F-ETL-011**。  
**Handoff**：`workspace/feature_unit_handoff/F-ETL-011.md`

## Contract

- `contract_docs/qualification_submission.schema.json`：**未改**；邻文件与共现使用既有 **`files[].payload_ref`** 与 **`document_type_hint`**。
- `contract_docs/qualification_bundle.schema.json` / `extraction_record.schema.json`：**未改**；`hint_provenance` / `warnings` 延续 F-ETL-010 语义。

## Code anchors

| 模块 | 说明 |
|------|------|
| `src/specaudit/etl/route_candidates.py` | `score_route_candidates`、`build_classifier_allowlist`、`sibling_entries_for_payload` |
| `src/specaudit/etl/classifier_json.py` | 分类器 JSON Schema + allowlist 强制 |
| `src/specaudit/etl/classifier_openai.py` | 窄域 system 提示 + `coerce_classifier_json` |
| `src/specaudit/etl/visual_routing.py` | `merge_target_type_with_visual_route(..., allowed_document_types=..., route_candidate_warnings=...)` |
| `src/specaudit/etl/bundle.py` | OCR 后计算 allowlist，再调视觉合并；传入全包 `files` 算邻文件 |
| `src/specaudit/etl/route_strategy.json` | **`route_candidate_rules`** 默认规则表（可 `SPECAUDIT_ROUTE_STRATEGY_PATH` 覆盖） |

## M0 对照表

- **路径**：`workspace/data/routing-baseline/reports/F-ETL-011-m0-comparison.md`
- **命令**：见该文件与 `workspace/data/routing-baseline/RUNBOOK.md`

## Tests

```bash
pytest tests/etl/test_f_etl_011_route_candidates.py -q
pytest tests/etl -q
```

## Status

**实现已落地**（候选规则、窄域分类、JSON 校验、超长路径告警、legacy 分类器回退）。**标 `features.json` done** 仍须 Integrator 确认依赖 **F-ETL-010 / F-ETL-013** 已 done，并补齐 **`topology_gate_evidence`**（见 handoff W6）。
