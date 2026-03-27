# F-RSN-004 — 会话首条消息（全文复制）

你是 **Architect / Integrator**，**仅**负责 **`F-RSN-004`**（**阶段 C 第一轮：仅契约**）。本 Feature 在 `features.json` 中归属模块 **`reasoning`** 的契约演进，但**本轮不写 Reasoning 实现代码**。

## 硬约束

- **允许修改**：`workspace/decisions_log.md`、`workspace/contract_docs/**`（与 §3.4、PLAN-*、`optional_context`、`rule_catalog` 等相关的必要修订）。
- **禁止**：`src/specaudit/**`、`tests/**`。若业务上必须动源码，须**另开 Feature** 或在本 handoff 外获 Integrator 书面批准，并**不得**在本轮标 done。
- **契约同步**：凡新增字段、枚举、规则占位或默认策略，须与 `quality_gates.contract_docs_sync`（见 `features.json` → F-RSN-004）一致，并在 `decisions_log` **追加 D-xx**（勿覆盖历史条目）。

## 任务

在 **`workspace/docs/计划书.md` §3.4** 与 **`workspace/docs/补全计划书.md`** 阶段 C 前提下，完成 **「待闭合项」的业务裁决 + 契约落地**（实现代码留给 **F-RSN-005～008**）：

1. **审核基准日**：「有效期内」相对哪一天；与 `optional_context` 字段名、默认值、缺失时的策略 —— 在 D-xx 钉死，并反映到 `optional_context_schema.json` 等契约（若已有 D-POV-003 子条且不变，**显式引用**并声明无变更）。
2. **主体名称对齐**：严格相等 vs 归一化规则 —— D-xx + 契约中可机读表述（如规则输入约定）。
3. **负责人 vs 法人/实控人**：是否独立材料、与平台表对齐 —— D-xx。
4. **财报与税务时间窗口**：§3.2 与 §3.2.1 并存时的**自动化真源**或分渠道配置 —— D-xx；与 **F-ETL-004** 产出的 `financial_statement` 字段对齐说明写入契约或 D-xx 交叉引用。
5. **「四流合一」与两套交易链**：最小可验字段集、`needs_manual_review` 策略 —— D-xx + `rule_catalog` / `optional_context` 必要占位或约束说明。
6. **产权证明无明确有效期**：通过 / 人工 / 缺字段策略 —— D-xx。

## 必读（按顺序）

1. `workspace/features.json` → **F-RSN-004**
2. `workspace/docs/计划书.md` **§3.4**
3. `workspace/docs/补全计划书.md` **§5 阶段 C**、**§3.4 执行约定**
4. `workspace/decisions_log.md` — **D-POV-003**、**D-POV-011**（及与本批相关的 D-xx）
5. `workspace/contract_docs/rule_catalog.yaml`、`optional_context_schema.json`、`reasoning_input.schema.json`、`audit_result_schema.json`

## 依赖与顺序

- **无硬依赖**（可与 ETL/其他并行），但 **F-RSN-005～008 开工前** 须本 Feature **done**（契约与 decisions_log 已钉死）。
- 分发 **第二轮** 时：各 Agent **必须先读本轮新增的 D-xx**，避免与契约冲突。

## 与通用 Prompt 的配合

- **本轮不写 `src/`**：可不贴 `enterprise-ai-workflow-template/prompts/feature-unit.prompt.md` 全量（该模板侧重实现+测试）。若需统一口径，可仅采用其中 **「契约/文档同步、Topology Gate 证据」** 段落自行裁剪。
- **文档**：新建/更新 **`docs/api/by-feature/F-RSN-004.md`**（规格摘要，供第二轮 Feature Unit 引用）。
- 若 Integrator 要求对外 API 叙事一致，可另将 `docs/api/FEATURE_UNIT_PROMPT.md` 中的 **`{{FEATURE_ID}}`** 替换为 **F-RSN-004**，**仅**用于起草 `by-feature` 文档（勿越权改他人 Feature）。

## 交付报告（简）

- Feature ID: **F-RSN-004**
- 新增/修订的 **D-xx** 列表（标题一行一条）
- 改动的 **`workspace/contract_docs/**`** 路径列表
- **`docs/api/by-feature/F-RSN-004.md`** 是否已更新
- 明确声明：**未修改** `src/specaudit/**`、`tests/**`
- 风险：第二轮并行时 **bundle_rules / rule_catalog** 合并冲突的规避建议（交给 Integrator）
