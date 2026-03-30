# F-ETL-013 — 会话首条消息（全文复制）

你是 **Feature Unit**，**仅**负责 **`F-ETL-013`**，模块 **`etl`**（本批以 **数据 + 文档 + 可选脚本** 为主，可无 `src/specaudit/etl` 业务分叉）。

## 硬约束

- **禁止**在仓库提交 **API Key**、客户隐私明文；黄金包若需脱敏，在 **`decisions_log` D-xx** 说明处理方式。
- 成果须 **可复现**：他人可按文档在本地或 CI 复跑「仅规则」对照与计数步骤（不要求与真机模型一致）。
- **`F-ETL-010` 不得开工**（不建议标 done）直至本 Feature **M0 checklist** 在全量计划 §4 意义下可验收。

## 规格真源

1. **`workspace/docs/规则保底与LLM增召回-全量实施计划.md`** — §3 **M0**、§4 **M0**、**§8**（分组与顺序）。
2. **`docs/api/by-feature/F-ETL-013.md`**

## 任务（WBS）

### W1 — 黄金包与真值表

- 至少 **N≥3** 个黄金包（味之轩、史大腿、汇通类等，**脱敏**后）登记标识符于 **D-xx**。
- 为每包建立 **路由真值表**：路径/文件名模式 → **期望 `document_type`**（CSV/JSON/YAML 均可），放入 **`workspace/data/routing-baseline/`**（或 D-xx 指定路径，须进仓或子模块指针）。

### W2 — 指标与对照步骤

- 文档化或脚本化：**`unknown` 计数**、误路由列表、**`MISSING_*` 与 ETL 错误**交叉对照（可与现有 inspect / pytest 衔接）。
- **一次试跑**归档：输出样例（JSON 或 Markdown）路径写入 **by-feature** 与 **D-xx**。

### W3 — 基线报告模板

- 固定章节：数据集版本、日期、规则-only 对照、已知局限；供 **F-ETL-011** 填「相对 M0」表。

### W4 — 文档与登记

- 填满 **`docs/api/by-feature/F-ETL-013.md`**。
- **`workspace/decisions_log.md`**：**D-ETL-013-M0**（或等价 ID）。

## 验收（对齐 §4 M0）

- [ ] §4 M0 三条 checklist 均可指向 **仓库内路径** 或 **受控子模块**。
- [ ] **F-ETL-011** 负责人可仅凭你的产出填写「前后对照」表头与基线列。

## 非目标

- 不接硅基流动、不改 `route_strategy` 预算（属 **F-ETL-010 M2**）。

## 依赖

- **F-ETL-007**（主干 done，便于对照 Route 行为）。

## 与通用 Prompt 的配合

1. **`docs/api/FEATURE_UNIT_PROMPT.md`** → **`F-ETL-013`**
2. **`feature-unit.prompt.md`** → **`[MODULE_ID]`** = **`etl`**

---

## 交付报告（可复制给 Integrator）

- **Feature ID**: `F-ETL-013`
- **真值表路径**: `workspace/data/routing-baseline/packages/golden-weizhixuan-m0.json`、`golden-shidataui-m0.json`、`golden-huitong-m0.json`
- **基线报告样例路径**: `workspace/data/routing-baseline/samples/m0-bundle-report-smoke-2026-03-30.json`；模板 `workspace/data/routing-baseline/templates/M0-baseline-report.md`
- **decisions_log**: `D-ETL-013-M0`
- **Topology Gate（Integrator 已收口）**: `gate_decision=pass`，`run_id=72ee711b-4557-40ed-9c48-2aa3f9e13936`，产物 `reports/topology-gate-result.json` / `.sarif` / `metrics/`；`features.json` 中 **F-ETL-013** 已 **done**
