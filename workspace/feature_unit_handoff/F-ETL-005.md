# F-ETL-005 — 会话首条消息（全文复制）

你是 **Feature Unit**，**仅**负责 **`F-ETL-005`**，模块 **`etl`**。

## 硬约束

- 只在 `context_map.json` 中 **etl** 的 `owned_paths` 内改动：`src/specaudit/etl/**`、`tests/etl/**`
- 契约同步见 `features.json` 本条 `quality_gates.contract_docs_sync`
- `docs/api/by-feature/F-ETL-005.md`；模块级 Topology Gate

## 任务

**味之轩迭代 M1**（见 **`workspace/docs/味之轩ETL全链路验收与迭代计划.md` §4 M1**）：在 **入 VLM / 多模态 API 之前** 对栅格 PNG（或统一入口）做 **可配置** 的降采样/压缩，使单图 **不超过** 方舟等接口的字节/边长限制，避免 `InvalidParameter.OversizeImage`；**执照**仍以 **阿里云 Recognize*** 为主路径，避免无谓大图外呼。

## 必读

1. `workspace/features.json` → **F-ETL-005**
2. `workspace/docs/味之轩ETL全链路验收与迭代计划.md` §3 标签 E-Extract、§4 M1
3. `src/specaudit/etl/media.py`、`bundle.py` 中调用链

## 依赖

- 无硬依赖。

## 与通用 Prompt 的配合

1. **`docs/api/FEATURE_UNIT_PROMPT.md`** → **`{{FEATURE_ID}}`** = **`F-ETL-005`**
2. **`enterprise-ai-workflow-template/prompts/feature-unit.prompt.md`** → **`[MODULE_ID]`** = **`etl`**

## 文档

- **`docs/api/by-feature/F-ETL-005.md`**

## 交付报告

（同 `feature-unit.prompt.md` 模板；Feature ID：**F-ETL-005**）
