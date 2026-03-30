# F-RSN-011 — 会话首条消息（全文复制）

你是 **Feature Unit**，**仅**负责 **`F-RSN-011`**，模块 **`reasoning`**。

## 硬约束

- 只在 **`src/specaudit/reasoning/**`、`tests/reasoning/**`** 与 **`workspace/contract_docs/**`**（仅当需澄清 `audit_result` / OpenAPI **描述** 而非改字段形状）内改动；**不**在 ETL、web 路由内实现业务分叉。
- **必须保留 F-RSN-010 行为**：`audit_depth`（`p0_gate` / `p1_full`）、`_audit_depth()` 旧字段映射、`bundle_rules` 阶段 1→2 边界、执照**过期**在 `p0_gate` 下为 **warning** / `p1_full` 下为 **error**。本 Feature **只**收紧「执照硬缺失是否列全」，**不**删除或弱化上述逻辑。
- 合并前 **`pytest tests/reasoning`**、**`ruff check`**（触及路径）通过；契约 **无字段级破坏性变更**（`hard_missing` 仍为数组，仅元素个数可能增加）。

## 规格真源（必读顺序）

1. **`workspace/docs/门禁缺件完整列表实施计划.md`**（全文）— 边界 §4、技术要点 §5、验收表 §6。
2. **`docs/api/by-feature/F-RSN-010.md`** — 阶段矩阵与门禁语义；实现后 **`docs/api/by-feature/F-RSN-011.md`** 与之对照。
3. 现状代码：**`src/specaudit/reasoning/license_rules.py`** 中 **`audit_structured_license`**（早退点：`MISSING_USCC`、`MISSING_VALID_UNTIL` 等）。

## 任务（模块级 WBS）

### W1 — 行为盘点与基线测试

- 在 **`license_rules.audit_structured_license`** 列出所有 **`return AuditResult`** 分支及写入的 **`hard_missing` / `rule_violations`**。
- 确认 **`bundle_rules.audit_qualification_bundle`** 对执照子结果 **仅** `extend(sub.hard_missing)` / `extend(sub.rule_violations)`，**不**二次截断列表。
- 新增 **`tests/reasoning/test_f_rsn_011.py`**（可先提交 **失败用例** 再实现）：至少覆盖实施计划 §6.1 表格 **#1～#3**（见下「验收矩阵」）。

### W2 — 核心实现：收集式执照缺件

- 将 **可并存** 的执照 **硬缺失**（至少 **`MISSING_USCC`** 与 **`MISSING_VALID_UNTIL`** 所对应条件）改为 **先全部检测、再一次性 append** 到同一 `hard_missing` 列表；**禁止**在仅缺 USCC 时 `return` 导致跳过 `valid_until` 检查。
- **裁决顺序（钉死）**：
  - 若 **`hard_missing` 非空**：`verdict` 为 **`fail`**（与 `_worst_verdict` 一致），`summary_for_operator` 建议含 **条数** 或明确「多项缺件」（与现网单条摘要兼容即可）。
  - **仅当** `valid_until` 已解析且非「缺件」语义时，才进入 **`validity_status` → 过期 / unparsed** 分支。
  - **冲突**：若同时满足「营业期限缺失」与「可解析为过期日期」— 按实施计划 **缺件优先**：先收 **`MISSING_VALID_UNTIL`**，**不**再对同字段报过期（需在代码注释或 `decisions_log` 一句说明）。
- **`audit_depth` 参数**：继续通过 **`audit_structured_license(..., audit_depth=...)`** 传入（与 F-RSN-010 一致）；**过期**分支 severity **不得**被本重构回退。

### W3 — 集成与回归

- 跑全量 **`pytest tests/reasoning`**，重点回归：**`test_f_rsn_001.py`**（structured_license / 过期）、**`test_f_rsn_010.py`**（p0_gate / 过期 warning / 阶段 2 跳过）。
- 检索仓库 **`hard_missing[0]`** 或 **「仅一条缺件」** 假设；若有测试/文档断言条数==1，按新语义更新。

### W4 — 契约与对外描述（非必须改 JSON）

- **`audit_result_schema.json`**：若仅「数组元素个数」变化，通常 **无需** 改 schema；若 OpenAPI 有「最多一条」类描述，删改歧义句。
- **`docs/api/openapi.yaml`**（若存在 `hard_missing` 描述）：同步「可多条」。

### W5 — 文档与留痕

- 填写 **`docs/api/by-feature/F-RSN-011.md`**（Summary、矩阵行、Tests、与 F-RSN-010 关系）。
- **`workspace/docs/门禁缺件完整列表实施计划.md`**：将 §10 状态改为 **已立项 / 交付中**，并链至本 handoff。
- **`workspace/decisions_log.md`**：追加 **`D-RSN-011`**（选择：执照收集式缺件、缺件优先于过期、与 F-RSN-010 正交）。

### W6 — `features.json` 与 Topology Gate（Integrator 可代劳）

- 将 **`F-RSN-011`** 标为 **`done`** 时补齐 **`topology_gate_evidence`** 与 **`by_feature_doc`**。

## 验收矩阵（自动化最低线）

| ID | 场景 | 期望 |
|----|------|------|
| R1 | `qualification_bundle` 中执照 `structured` **同时**缺 USCC 且 `valid_until` 空/缺 | `hard_missing` **≥2 条**，且同时含 **`MISSING_USCC`** 与 **`MISSING_VALID_UNTIL`**（或文档等价编码）；**不得**仅一条 |
| R2 | 仅缺 USCC | 仅 **`MISSING_USCC`**，**1 条** |
| R3 | 仅缺营业期限 | 仅 **`MISSING_VALID_UNTIL`**，**1 条** |
| R4 | `p1_full` + 有效字段 + 过期日期 | **`PLAN-3.2-G2` error**（回归 F-RSN-001） |
| R5 | `p0_gate` + 有效字段 + 过期日期 | **`PLAN-3.2-G2` warning**（回归 F-RSN-010） |

## 非目标（本期不做）

- **`etl_error_mapping`** 多单条 `hard_missing`（实施计划 §5.3 二期）。
- **阶段 2** 跨类型缺件聚合（身份证/交易链等一并列全）。

## 依赖

- **F-RSN-010**（须已在主干落地：`audit_depth`、过期 severity）。

## 与通用 Prompt 的配合

1. **`docs/api/FEATURE_UNIT_PROMPT.md`** → 替换 Feature ID 为 **`F-RSN-011`**
2. **`enterprise-ai-workflow-template/prompts/feature-unit.prompt.md`** → **`[MODULE_ID]`** = **`reasoning`**

## 文档清单

| 文档 | 动作 |
|------|------|
| `docs/api/by-feature/F-RSN-011.md` | **新建/填满** |
| `workspace/docs/门禁缺件完整列表实施计划.md` | 更新 §10 状态 |
| `workspace/decisions_log.md` | **D-RSN-011** |
| `docs/api/by-feature/F-RSN-010.md` | 可选：§6.2 增加「F-RSN-011 闭合后」一句 |

---

## 交付报告（可复制给 Integrator）

- **Feature ID**: `F-RSN-011`
- **规格真源**: `workspace/docs/门禁缺件完整列表实施计划.md`
- **实现摘要**:
  - **`audit_structured_license`**：先累积 **`MISSING_USCC`** / **`MISSING_VALID_UNTIL`**，再统一返回 **`hard_missing`**；**缺件优先于过期**；与 **`audit_depth`**（`p0_gate` / `p1_full`）下 **`PLAN-3.2-G2`** severity 正交
  - **`hard_missing` 非空即 fail** 不变
- **契约**: 无破坏性 schema 变更（`hard_missing` 仍为数组，可多元素）
- **decisions_log**: **D-RSN-011**
- **文档**: `docs/api/by-feature/F-RSN-011.md`；`workspace/docs/门禁缺件完整列表实施计划.md` §10
- **测试**（本地）: `pytest tests/reasoning` — **45 passed**；`tests/reasoning/test_f_rsn_011.py` R1–R5
- **Topology Gate**:
  - **gate_decision**: `pass`
  - **policy_version**: `topology_assets_pack_20260316_163932`
  - **run_id**: `5bb5581f-350c-46b0-8b4d-a94be720cd4a`
  - **artifacts**: `reports/topology-gate-result.json`、`reports/topology-gate.sarif`、`reports/metrics/topology-gate-metrics.json`
  - **by_feature_doc**: `docs/api/by-feature/F-RSN-011.md`
