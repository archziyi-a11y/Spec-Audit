# F-RSN-001 — Reasoning 无状态审核（`structured_license` / `etl_error` → `audit_result`）

**Feature ID：** `F-RSN-001`  
**模块：** `reasoning`（`context_map.json` → `module_id: reasoning`）  
**契约基线：** `decisions_log.md` § D-POV-007（`CONTRACT_BASELINE_POV_2026-03-25`）

## 范围

本页仅描述 **Reasoning 阶段 POV 基础能力**：

- 入参：`reasoning_input.schema.json` 中的 **`structured_license`**（`business_license_schema.json`）与 **`etl_error`**（`error_envelope.schema.json`），可选 **`optional_context`**（`optional_context_schema.json`）。
- 出参：满足 **`audit_result_schema.json`** 的 **`audit_result`**（`verdict`、`hard_missing`、`rule_violations`、`summary_for_operator` 等）。

**不**展开 **`qualification_bundle` 主路径** 的全量规则与 PLAN-* 分层细节（见 **F-RSN-002** 与 `bundle_rules` 实现）；编排层若只跑单执照链路，可只关心本节。

## 程序入口（Python）

- **包：** `specaudit.reasoning`
- **主函数：** `audit_from_reasoning_input(data: Mapping[str, Any], *, audit_id: UUID | None = None, checked_at: datetime | None = None) -> dict[str, Any]`
- **语义：** 无状态；**不**调用 VLM；**不**解析 OpenClaw 请求信封。
- **成功/失败：** 始终返回 **可 JSON 序列化** 的 `audit_result` 形状 dict（不抛业务异常）；入参无法匹配 `reasoning_input` 三分支之一时，返回 `verdict=needs_manual_review` 且 `rule_violations` 含 **`RSN-INVALID-INPUT`**（与实现一致）。

## `reasoning_input` 分支（须互斥）

| 主键 | 说明 |
|------|------|
| `structured_license` | ETL 成功产出的执照结构化 JSON（见 F-ETL-001） |
| `etl_error` | ETL 失败时的 `error_envelope`（`code` / `message` / `details`） |
| `qualification_bundle` | 材料包聚合输入；**全量规则与展示侧重见 F-RSN-002** |

可选同级字段：**仅** `optional_context`（与上表主键组合须符合 schema，不得多写未声明顶层键）。

## `optional_context`（与 F-RSN-001 直接相关）

- **`audit_as_of_date`**：审核「有效期」类规则的基准日；**未提供**时，Reasoning 使用本次 `checked_at` 的 **UTC 日历日**（见 D-POV-003）。
- **`channel`**：可选，渠道标识。
- **`four_flows_strictness`**：主要作用于 **bundle / §3.2.1-3.1** 路径；单执照 POV 可忽略（详见 F-RSN-002）。

## `audit_result` 与 `verdict`

| `verdict` | 前端理解 |
|-----------|----------|
| `pass` | 当前 POV 规则下自动通过 |
| `fail` | 硬缺失或明确规则违反（见 `hard_missing` / `rule_violations`） |
| `needs_manual_review` | 无法可靠自动结论或需人工兜底（低置信度、文档类型未知、上游 ETL 失败映射等） |

- **`rule_violations[].rule_id`**：业务侧以 **`PLAN-*`** 为主（见 `rule_catalog.yaml`）；实现侧可含 **`RSN-*`**（须与 schema 模式一致）。
- **`hard_missing[].code`**：如 `MISSING_USCC`、`ILLEGIBLE_SCAN` 等，与 `message` / `details` 一并展示即可。

## `etl_error` → `audit_result`（与 `qualification-pipeline.yaml` error_policy 对齐）

上游 **`error_envelope.code`**（节选）与 Reasoning 侧 **典型 `verdict`** 对应关系如下（**分支逻辑以 `code` 为准**）：

| ETL `code` | 典型 `verdict` | 说明 |
|------------|----------------|------|
| `ETL_EXTRACT_FAILED` | `needs_manual_review` | `hard_missing` 常带 `ILLEGIBLE_SCAN`，`details.etl_code` 保留原码 |
| `ETL_VLM_TIMEOUT` | `needs_manual_review` | 可提示重试或人工 |
| `ETL_UNSUPPORTED_MEDIA` | `fail` | 媒体/类型不支持 |
| `ETL_PAYLOAD_UNREADABLE` | `fail` | 负载不可解码等 |
| 其他未列明 ETL 码 | `needs_manual_review` | 保守映射，避免伪造业务字段 |

## 前端展示建议

- **结构化成功路径：** 优先展示 `verdict` + `summary_for_operator`；`fail` 时列出 `hard_missing` 与 `rule_violations` 的 `message`。
- **ETL 失败经 Reasoning 映射：** 仍呈现 **审核结果** 形态（非 `skill_error`）；与编排层 **HTTP/Skill** 的互斥关系见 **F-SKL-001**。
- **不要**用自然语言 `message` 作为唯一分支条件；与 `error_codes.yaml` 约定一致时以 **`code`** / **`rule_id`** 为准。

## 示例 JSON（仓库内）

- 入参：`structured_license` — [`../examples/reasoning_input.structured_license-F-RSN-001.json`](../examples/reasoning_input.structured_license-F-RSN-001.json)
- 入参：`etl_error` — [`../examples/reasoning_input.etl_error-F-RSN-001.json`](../examples/reasoning_input.etl_error-F-RSN-001.json)
- 出参：`audit_result`（与 `audit_from_reasoning_input` 输出同形）— [`../examples/audit_result.pass-F-RSN-001.json`](../examples/audit_result.pass-F-RSN-001.json)

通用占位（无 Feature 前缀）亦可参考：[`../examples/audit_result.pass.json`](../examples/audit_result.pass.json)。

## 引用契约文件

- `workspace/contract_docs/reasoning_input.schema.json`
- `workspace/contract_docs/audit_result_schema.json`
- `workspace/contract_docs/business_license_schema.json`
- `workspace/contract_docs/error_envelope.schema.json`
- `workspace/contract_docs/optional_context_schema.json`
- `workspace/contract_docs/error_codes.yaml`
- `workspace/contract_docs/rule_catalog.yaml`
- `workspace/contract_docs/qualification-pipeline.yaml`

---

**未覆盖其他 Feature；合并由 Integrator 负责。**
