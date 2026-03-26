# F-RSN-002 — 材料包 Reasoning（`qualification_bundle` + `rule_catalog` / PLAN-*）

**Feature ID：** `F-RSN-002`  
**模块：** `reasoning`（`context_map.json` → `module_id: reasoning`）  
**契约基线：** `decisions_log.md` § D-POV-007（`CONTRACT_BASELINE_POV_2026-03-25`）  
**四流严格度语义：** `decisions_log.md` § **D-POV-010**（与 `optional_context.four_flows_strictness`、verdict / `rule_violations.severity` 联动）

## 范围

本页描述 **材料包主路径**（`reasoning_input.qualification_bundle`）上的规则执行与展示语义（《计划书》3.2.1 成套性规则）：

- 入参：`reasoning_input.schema.json` → **`qualification_bundle`**（`qualification_bundle.schema.json`）+ 可选 **`optional_context`**（`optional_context_schema.json`）。
- 出参：**`audit_result_schema.json`** 的 **`audit_result`**；`rule_violations[].rule_id` 以 **`PLAN-*`** 为主（见 `rule_catalog.yaml` 与《计划书》§3.2.1）。
- **单执照** `structured_license` / **`etl_error`** 路径见 **F-RSN-001**。

## 程序入口（Python）

- **`audit_qualification_bundle`**（`specaudit.reasoning.bundle_rules`）：给定 `QualificationBundle`、`optional_context`、时间与 `audit_id`，产出 **`AuditResult`**（先执照子规则，再计划书 3.2.1 分层规则）。
- 与 `audit_from_reasoning_input` 的衔接：当 `reasoning_input` 选择 **`qualification_bundle`** 分支时，由 **`specaudit.reasoning.audit`** 路由到上述逻辑（实现以 `src/specaudit/reasoning/audit.py` 为准）。

## `optional_context.four_flows_strictness`（计划书 3.2.1-3.1 四流合一）

- **取值**：`strict` | `lenient` | `observe`（见 `optional_context_schema.json`）。
- **缺省**：未提供时按 **`strict`**（D-POV-010）。
- **作用域**：主要影响 **PLAN-3.2.1-3.1**（`transaction_chain_document` 上 **四流合一是否齐备**）时 **`rule_violations[].severity`** 的映射；**不**改变「缺少整条交易链材料」等情形（仍可为 `error`）。

| mode | 四流未齐备时（在已有交易链材料前提下） |
|------|----------------------------------------|
| `strict` | `severity=error` → 通常汇总为 **`verdict=fail`**（若无更高优先级的 hard_missing） |
| `lenient` | `severity=warning` → 汇总为 **`verdict=needs_manual_review`** |
| `observe` | `severity=info` → 汇总为 **`verdict=needs_manual_review`**（仅观测，不自动否决） |

**Verdict 汇总（实现）**：存在 **`hard_missing`** → `fail`；否则若任一 `rule_violations.severity` 为 **`error`** → `fail`；否则若存在 **`warning`** → `needs_manual_review`；否则若存在 **`info`** → `needs_manual_review`；否则 `pass`。详见 `bundle_rules._worst_verdict`。

## 规则分层（POV 子集示意）

| 锚点 | 说明（摘要） |
|------|----------------|
| PLAN-3.2.1-1.1 / PLAN-3.2-G1 | 身份证材料与有效期 |
| PLAN-3.2.1-2.2 等 | 经营场所租赁/产权 |
| **PLAN-3.2.1-3.1** | 两套业务链 + **四流合一**（`four_flows_strictness` 生效处） |
| PLAN-3.2.1-3.2 / PLAN-3.2-G5 等 | 财报等 |
| 其他 | 系统备案、税务等（见 `bundle_rules.py`） |

## 测试与夹具（回归参考）

- 测试：`tests/reasoning/test_f_rsn_002.py`（及 `test_f_rsn_001.py` 中与共享路径相关部分）。
- 夹具示例：`tests/reasoning/fixtures/qualification_bundle_*.json`（味之轩 / 史大腿 / 汇通 / 缺失链等）。

## 必读契约

- `workspace/contract_docs/reasoning_input.schema.json`  
- `workspace/contract_docs/qualification_bundle.schema.json`  
- `workspace/contract_docs/optional_context_schema.json`  
- `workspace/contract_docs/audit_result_schema.json`  
- `workspace/contract_docs/rule_catalog.yaml`  

---

未覆盖其他 Feature；合并由 Integrator 负责。
