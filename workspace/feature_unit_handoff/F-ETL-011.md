# F-ETL-011 — 会话首条消息（全文复制）

你是 **Feature Unit**，**仅**负责 **`F-ETL-011`**，模块 **`etl`**。

## 硬约束

- 只在 **`src/specaudit/etl/**`、`tests/etl/**`** 内改动业务逻辑；契约变更须同步 **`workspace/contract_docs/qualification_submission.schema.json`**、**`qualification_bundle.schema.json`**（及 Integrator 合并 **`docs/api/openapi.yaml`**）。
- **模型/分类器**仅做 **窄任务**：在 **封闭集合** `DOCUMENT_TYPE_IDS`（`src/specaudit/etl/catalog.py`）内输出 **`document_type`** 或 **Top-K**；**禁止**开放式胡编类型；非法输出须被 **校验器拒绝** 并 **回退**（`unknown` 或保留路径 hint，与 **`decisions_log` D-xx** 一致）。
- **依赖 `F-ETL-013`（M0）done**、**`F-ETL-010`（M1+M2）done** 后再标本 Feature **done**（`features.json` 已列依赖）。
- 合并前 **`pytest tests/etl`**、**`ruff check`**（触及路径）通过。

## 规格真源（必读顺序）

1. **`workspace/docs/规则保底与LLM增召回-全量实施计划.md`** — §3 **M3**、§4 **M3**、**§8 组 C**。
2. **`workspace/data/routing-baseline/RUNBOOK.md`** — M0 基线语义（含 §0 规则基线 vs 汇通包角色）。
3. **`docs/api/by-feature/F-ETL-011.md`**
4. 现状：**`src/specaudit/etl/bundle.py`**（Route）、**`visual_routing.py`**（含 `merge_target_type_with_visual_route` 等）、**`route_strategy.json`**。

## 任务（模块级 WBS）

### W1 — 候选生成（可配置规则集）

- 为单文件或单包引入 **显式候选列表**来源：路径片段、同目录邻文件、文件名关键词打分等（具体规则 **可配置**，**禁止**硬编码仅味之轩一家）。
- **单元测试**覆盖：正常路径、**恶意/超长路径**、空候选回退。

### W2 — 窄域重排 / 分类

- 调用分类器/VLM 时 **仅**在候选集或 `DOCUMENT_TYPE_IDS` 内输出；输出 **JSON Schema** 校验；失败按 D-xx 回退 **unknown** 或 **zip 路径 hint**。
- **`hint_provenance` / `warnings`**：可观测「规则候选 vs 模型采纳」，与 **F-ETL-010 M2** 预算配合（超限则跳过模型）。

### W3 — 与视觉路由合成顺序

- 与 **`merge_target_type_with_visual_route`**（及同类合成点）的 **先后顺序** 在 **`decisions_log` D-xx** 钉死；改顺序须更新测试与文档。

### W4 — M0 对照表（验收硬门槛）

- 使用 **`F-ETL-013`** 落盘的 **`workspace/data/routing-baseline/packages/golden-*-m0.json`** 与 **`scripts/m0_baseline_bundle_report.py`**（见 RUNBOOK）。
- 产出 **「相对 M0 基线」前后对照表**（Markdown/JSON 均可）：至少覆盖 §4 M3 要求的 **文档化对比**（不要求承诺百分比，要求 **before/after 可核对**）。
- **按包分栏**注明：路由规则回归 vs 脏烟测/抽取失败预期（见 RUNBOOK §0）。

### W5 — 文档与登记

- 更新 **`docs/api/by-feature/F-ETL-011.md`**（含对照表路径、命令）。
- **`workspace/decisions_log.md`**：**D-ETL-011**（候选规则版本、合成顺序、回退策略）。

### W6 — `features.json` 与 Topology Gate（Integrator 可代劳）

- 标 **`done`** 时补齐 **`topology_gate_evidence`**。

## 验收矩阵（最低线）

| ID | 场景 | 期望 |
|----|------|------|
| R1 | 合法候选 + 模型输出合法类型 | `document_type` ∈ 目录；`hint_provenance` 或 warnings 可区分规则/模型 |
| R2 | 模型输出非法类型 / Schema 失败 | **不**静默采纳；回退行为符合 **D-xx** |
| R3 | 超长路径 / 恶意输入 | **不**崩溃；有明确 warnings 或跳过 |
| R4 | 对照 **M0** | **前后对照表**已归档并可复现（路径写入 by-feature 或 D-xx） |

## 非目标（本期不做）

- **Reasoning / bundle_rules** 缺件编排（**F-RSN-012**）。
- **云 OCR 双阶段全量**（**F-ETL-012**）；本期仅保证 Route 与后续 Extract **接口不破坏**。

## 依赖

- **F-ETL-010**、**F-ETL-007**、**F-ETL-013**（见 `features.json`）。

## 与通用 Prompt 的配合

1. **`docs/api/FEATURE_UNIT_PROMPT.md`** → **`F-ETL-011`**
2. **`enterprise-ai-workflow-template/prompts/feature-unit.prompt.md`** → **`[MODULE_ID]`** = **`etl`**

## 文档清单

| 文档 | 动作 |
|------|------|
| `docs/api/by-feature/F-ETL-011.md` | 填满交付与对照表索引 |
| `workspace/decisions_log.md` | **D-ETL-011** |
| `docs/api/openapi.yaml` | 若对外暴露新字段，Integrator 合并 |

---

## 交付报告（可复制给 Integrator）

- **Feature ID**: `F-ETL-011`
- **规格真源**: `workspace/docs/规则保底与LLM增召回-全量实施计划.md` §4 M3
- **实现摘要**: `route_strategy.json` → **`route_candidate_rules`**；OCR 后 **`build_classifier_allowlist`** → **`merge_target_type_with_visual_route`**（窄域 + warnings）；**`classifier_json`** 校验失败 → `unknown` + `warnings`；超长 `payload_ref` → 告警并跳过路径规则。
- **M0 对照表路径**: `workspace/data/routing-baseline/reports/F-ETL-011-m0-comparison.md`
- **decisions_log**: **D-ETL-011**
- **测试**（本地）: `pytest tests/etl` — **39 passed，2 skipped**；含 **`test_f_etl_011_route_candidates.py`**
- **Topology Gate（Integrator 已收口）**: `gate_decision=pass`，`run_id=018b464c-4a70-4677-8219-07dd9c7188fa`；`reports/topology-gate-result.json` / `.sarif` / `metrics/`；**`features.json` 中 F-ETL-011 已 done**（前置 F-ETL-010、F-ETL-013 已验收）
