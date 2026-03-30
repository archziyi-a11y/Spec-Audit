# F-ETL-013 — M0 路由/字段召回基线

## Summary

**全量计划 M0**（`workspace/docs/规则保底与LLM增召回-全量实施计划.md` §3/§4）：为 **F-ETL-011** 提供可引用的 **M0 基线真源**——至少 **3** 个包标识下的 **路径规则层**真值表（路径/文件名 → 期望 `document_type_hint`，与当前 **`zip_import._guess_document_type_hint`** 对齐）、**可复现校验**、**`unknown`/ETL 错误** 与 **`MISSING_*`** 的对照步骤、**基线报告模板**与 **一次试跑**样例。默认 **无** `src/specaudit/etl` 业务逻辑变更。

**是否「过拟合」**：表与实现函数对齐是 **刻意的回归基线**（改规则则改表），不是把脏数据当「理想标签」。**汇通类**在历史上常为 **脏数据 / ETL 烟测** 包——在 M0 中更宜作为 **规则边界与错误形态对照**，勿与味之轩类 **混成同一套「干净端到端金标准」**；细节见 **`workspace/data/routing-baseline/RUNBOOK.md` §0**。

**Handoff**：`workspace/feature_unit_handoff/F-ETL-013.md`  
**决策**：`workspace/decisions_log.md` **D-ETL-013-M0**

## Contract

通常 **不修改** `contract_docs/*`。真值表中的 `document_type_hint` 取值须在 `DOCUMENT_TYPE_IDS`（`src/specaudit/etl/catalog.py`）内或 **`null`**（表示 zip 规则不产出 hint）。

## 仓库路径索引（§4 M0 checklist）

| M0 项 | 路径 |
|--------|------|
| ≥3 黄金包路由真值表 | `workspace/data/routing-baseline/packages/golden-weizhixuan-m0.json`、`golden-shidataui-m0.json`、`golden-huitong-m0.json` |
| 指标与对照步骤 | `workspace/data/routing-baseline/RUNBOOK.md`；脚本 `scripts/m0_baseline_bundle_report.py`；交互 `scripts/inspect_bundle_from_zip.py` |
| 基线报告模板 + 试跑归档 | `workspace/data/routing-baseline/templates/M0-baseline-report.md`；`workspace/data/routing-baseline/samples/m0-bundle-report-smoke-2026-03-30.json` |
| 自动化回归（路径规则） | `tests/etl/test_routing_baseline_truth.py` |

## 使用说明（极简）

```bash
# 真值表 vs zip_import（零外呼）
python -m pytest tests/etl/test_routing_baseline_truth.py -q

# 材料包 JSON：unknown 计数、zip_path_hints、ETL 错误码
python scripts/m0_baseline_bundle_report.py path/to/包.zip --rule-only --json-out reports/m0.json
```

**语义**：`zip_path_hints` 反映 **仅路径规则**；最终 `document_type_counts` 可能因 **Extract** 失败仍为 `unknown`，见 RUNBOOK。

## Status

**in_progress / 待 Integrator 验收** — 产物已按 M0 落盘；**`F-ETL-010` 仍建议以 handoff 为准**：待本 Feature **M0 checklist** 与 Topology Gate 证据由合并方确认后再标 **F-ETL-013** done。

## Test Plan

| 范围 | 命令 |
|------|------|
| 路由真值表 | `pytest tests/etl/test_routing_baseline_truth.py -q` |
| 全 ETL 回归（非 M0 强制） | `pytest tests/etl -q` |
