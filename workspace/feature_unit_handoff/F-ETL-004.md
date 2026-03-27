# F-ETL-004 — 会话首条消息（全文复制）

你是 **Feature Unit**，**仅**负责 **`F-ETL-004`**，模块 **`etl`**。

## 硬约束

- 只在 `workspace/context_map.json` 中 **etl** 的 `owned_paths` 内改动：`src/specaudit/etl/**`、`tests/etl/**`
- 契约变更同步 `contract_docs/`（`financial_statement` 相关 schema 若新增须登记）
- 完成 `docs/api/by-feature/F-ETL-004.md`；模块级 Topology Gate 证据

## 任务

实现 **`workspace/docs/补全计划书.md` §5 阶段 B 交付物第 3 条**：在 **`document_type_hint` 对应 `financial_statement`** 且 **`kind=xlsx`** 时，增加 **openpyxl/pandas（非视觉）** 结构化解析路径，输出 **可契约校验** 的字段（至少：主体名称、报表类型、期间或推断锚点；完整字段以 `contract_docs` 演进为准）。

- **混合兜底**（低置信 / 解析失败）：可按《补全计划书》§3.2 走 **渲图 + VLM**，须可配置且可测。
- **与 F-ETL-003 协调**：若与 `bundle.py` 同一文件大改，建议 **在 F-ETL-003 合并后**开工，或两 Feature 指派同一执行者串行。

## 必读

1. `workspace/features.json` → **F-ETL-004**
2. `workspace/docs/补全计划书.md` §3.2、§5 阶段 B 交付物 3
3. `contract_docs/rule_catalog.yaml` → `financial_statement`
4. `src/specaudit/etl/bundle.py` 当前 xlsx 分支行为

## 文档

- `docs/api/FEATURE_UNIT_PROMPT.md` 中 **`{{FEATURE_ID}}` → `F-ETL-004`**
- **`docs/api/by-feature/F-ETL-004.md`**

## 交付报告

（同 F-ETL-003 模板，Feature ID 改为 F-ETL-004）
