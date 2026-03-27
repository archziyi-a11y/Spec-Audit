## Feature：F-RSN-004（reasoning / architect）— 阶段 C 第一轮：§3.4 契约闭合

### 目标

在**不改** `src/specaudit/**`、`tests/**` 的前提下，将《计划书》**§3.4 待闭合项**在 `workspace/decisions_log.md` **逐项钉死**，并同步 `workspace/contract_docs/**` 中 reasoning 相关契约（第二轮 **F-RSN-005～008** 的实现真源）。

### 裁决索引（D-xx）

| 条目 | 决策 ID | 摘要 |
|------|---------|------|
| 审核基准日 | **D-RSN-004-001** | 继承 **D-POV-003** 子条 1；字段 `audit_as_of_date`；缺省 = `checked_at` UTC 日历日 |
| 主体名称对齐 | **D-RSN-004-002** | 继承 **D-POV-003** 子条 2；NFC + trim + 空白折叠 + 区分大小写相等；见 `rule_catalog.yaml` → `subject_name_alignment` |
| 负责人 vs 法人/实控人 | **D-RSN-004-003** | 继承 **D-POV-003** 子条 3；平台表优先；负责人非默认强制 |
| 财报与税务时间窗口 | **D-RSN-004-004** | 继承 **D-POV-003** 子条 4；自动化以 **§3.2.1** 为准；财报 `structured` 与 **F-ETL-004** 对齐 |
| 四流合一与两套链 | **D-RSN-004-005** | 最小字段与 **D-POV-010** `four_flows_strictness`；见 `rule_catalog.yaml` → `structured_field_conventions.transaction_chain_document` |
| 产权无明确有效期 | **D-RSN-004-006** | 归属必验；`valid_until` 缺失不单独因「有效期」否决；见 `structured_field_conventions.property_rights` |

汇总条目：**D-RSN-004（索引）**（`decisions_log.md`）。

### 改动的契约文件（workspace）

- `workspace/decisions_log.md`（新增 D-RSN-004-001～006 与 D-RSN-004 索引）
- `workspace/contract_docs/rule_catalog.yaml`（`subject_name_alignment`、`structured_field_conventions`）
- `workspace/contract_docs/optional_context_schema.json`（描述性修订，**未**新增属性，与 `OptionalContext` Pydantic 模型一致）
- `workspace/contract_docs/audit_result_schema.json`、`workspace/contract_docs/reasoning_input.schema.json`（描述性修订）

### 依赖与顺序

- **无**硬依赖其他进行中的 Feature；**F-RSN-005～008** 开工前须本 Feature **done**。
- 与 **F-ETL-004** 交叉：`financial_statement` 的 `structured` 最小字段见 `docs/api/by-feature/F-ETL-004.md`。

### 合并冲突规避（Integrator）

第二轮并行修改 `bundle_rules.py` / `rule_catalog.yaml` 时，**先合并 F-RSN-004 契约与 D-xx**，各 Agent 再 rebase；`rule_catalog` 的新增块（`subject_name_alignment`、`structured_field_conventions`）为单一追加区，冲突时以 **`decisions_log` 最新 D-RSN-004-*** 为准。

---

文末声明：本文件仅覆盖 **F-RSN-004**；实现代码见 **F-RSN-005～008**。
