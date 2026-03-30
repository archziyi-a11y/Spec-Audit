# F-ETL-010 — 会话首条消息（全文复制）

你是 **Feature Unit**，**仅**负责 **`F-ETL-010`**，模块 **`etl`**。

## 硬约束

- 本 Feature **合并验收** 全量计划 **§4 M1 + §4 M2**（**无 F-ETL-010b**）：除网关与模型配置外，须交付 **预算/闸门/策略矩阵** 与可观测字段（见下）。
- **依赖 `F-ETL-013`（M0）done** 后再标本 Feature **done**（避免 011 无基线可对）。
- **API Key 仅环境变量**；禁止写入仓库、文档示例须占位符。
- 合并前 **`pytest tests/etl`**（触及路径）、**`ruff check`** 通过。

## 规格真源（必读顺序）

1. **`workspace/docs/规则保底与LLM增召回-全量实施计划.md`** — §3 **M1**、**M2**；§4 **M1**、**M2**；**§8**。
2. **`docs/api/VLM_INTEGRATION.zh-CN.md`**
3. **`docs/api/by-feature/F-ETL-010.md`**

## 任务 — M1（网关与模型）

- OpenAI 兼容 **Base URL / Key / Model** 环境变量（VLM 与 Classifier 可分设 **`SPECAUDIT_CLASSIFIER_*`**）。
- **MiniMax-M2.5**（或控制台等价 ID）文档示例片段（占位符 key）。
- 单测 **mock 优先**；**`@pytest.mark.siliconflow` 真机默认 skip**。

## 任务 — M2（闸门、预算、可审计）

- **`route_strategy.json`（或等价配置源）扩展**：**每包最大分类/VLM 次数**；超限跳过模型步骤并写 **`warnings`**，**单测覆盖**。
- **`fill_missing` / `override`** 与 **`optional_context` 或 env** 的组合 **策略矩阵**（一页表）+ **`decisions_log` D-xx**。
- **可观测**：**`hint_provenance`**（或既有 warnings 通道）+ **model_id 摘要**（合规前提下），便于排障与成本核算。

## 集成与回归

- 与 **F-ETL-007** Route 顺序兼容；不破坏 **Reasoning 真源**语义。
- 更新 **`docs/api/by-feature/F-ETL-010.md`**（M1+M2 分节）。

## 非目标

- **多候选 Route 全量**（**F-ETL-011**）。
- **云 OCR 优先链路全量**（**F-ETL-012**）。

## 依赖

- **F-ETL-002**、**F-ETL-007**、**F-ETL-013**。

## 与通用 Prompt 的配合

1. **`docs/api/FEATURE_UNIT_PROMPT.md`** → **`F-ETL-010`**
2. **`feature-unit.prompt.md`** → **`[MODULE_ID]`** = **`etl`**

---

## 交付报告（可复制给 Integrator）

- **Feature ID**: `F-ETL-010`
- **M1 摘要**:
  - **`vlm_factory._vlm_base_url()`**：`SPECAUDIT_OPENAI_BASE_URL` → `SPECAUDIT_SILICONFLOW_BASE_URL` → 官方默认
  - **`classifier_factory._classifier_base_url()`**：专用 → OpenAI → SiliconFlow → 默认
  - **`docs/api/VLM_INTEGRATION.zh-CN.md`** §8 硅基流动 + MiniMax（占位 Key、示例 env）
  - **`pyproject.toml`**：`siliconflow` marker；**`tests/conftest.py`**：默认收集 skip 真机，**`-m siliconflow`** 放行；**`tests/etl/test_siliconflow_live.py`** 烟测骨架
  - **decisions_log**：**D-ETL-010-M1**
- **M2 摘要**:
  - **预算**：`route_strategy.py` / `route_strategy.json` **budgets**；**`submission_budget.py`**；**`bundle.py` / `visual_routing.py` / `extract_license.py` / `extract_financial_statement_xlsx.py`** 接线；**`tests/etl/test_f_etl_010_budget.py`**
  - **`optional_context`**：`optional_context_schema.json`、**`reasoning/models.py`**、**`extract_qualification_bundle(..., optional_context=...)`**、**`web/routes/audit.py`**（multipart 先校验再解压）、**`openclaw_skill/audit.py`**
  - **可观测**：**`extraction_record.schema.json`** `hint_provenance` / `route_confidence`；VLM/Classifier **`model_id`** → **`format_model_meta_warning`** → `warnings`
  - **decisions_log**：**D-ETL-010-M2**（含策略矩阵）
  - **by-feature**：**`docs/api/by-feature/F-ETL-010.md`** 已按 M1/M2 重写
- **其它**：**`zip_import.py` / `test_zip_import.py`** 仅 E501 断行；**`tests/web/test_f_web_002_golden.py`** 适配新参数
- **测试**（本地一次跑通）: `pytest tests/etl tests/web tests/openclaw_skill` — **53 passed，2 skipped**；`pytest tests/reasoning` — **45 passed**；`ruff check src tests` — 通过
- **Topology Gate / `features.json`（Integrator 已收口）**: 在 **F-ETL-013** done 后，**F-ETL-010** 已标 **done**；`run_id=72ee711b-4557-40ed-9c48-2aa3f9e13936`（与 M0 同次门禁），产物见 `reports/topology-gate-*.json|sarif|metrics`
