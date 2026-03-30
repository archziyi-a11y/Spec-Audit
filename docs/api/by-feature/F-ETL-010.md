# F-ETL-010 — 硅基流动 / OpenAI 兼容 + 闸门与预算（M1+M2）

## Summary

本 Feature 在 `features.json` 中 **合并验收** 全量计划 **§4 M1 与 §4 M2**（**无 F-ETL-010b**）。

**依赖**：**`F-ETL-013`（M0）done** 后再标本 Feature **done**（流程门禁，可与实现并行开发）。

**真源**：`workspace/docs/规则保底与LLM增召回-全量实施计划.md` §3 **M1/M2**、§4、**§8**。  
**Handoff**：`workspace/feature_unit_handoff/F-ETL-010.md`

---

## M1 — 网关、文档、真机标记

### 环境变量（密钥仅 env，禁止写入仓库）

| 用途 | 变量 |
|------|------|
| VLM 启用 | `SPECAUDIT_VLM_ENABLED` |
| API Key | `SPECAUDIT_OPENAI_API_KEY` 或 `OPENAI_API_KEY` |
| Base URL | `SPECAUDIT_OPENAI_BASE_URL`；未设时回退 **`SPECAUDIT_SILICONFLOW_BASE_URL`**，再默认官方 `https://api.openai.com/v1` |
| VLM 模型 | `SPECAUDIT_VLM_MODEL`（示例：`MiniMaxAI/MiniMax-M2.5`，以平台为准） |
| 分类器专用 | `SPECAUDIT_CLASSIFIER_OPENAI_BASE_URL` → `SPECAUDIT_OPENAI_BASE_URL` → `SPECAUDIT_SILICONFLOW_BASE_URL` |

说明见 **`docs/api/VLM_INTEGRATION.zh-CN.md`** §2、§7、**§8（硅基流动 + MiniMax）**。

### 测试

- 默认：`pytest tests/etl`（mock / 本地逻辑）。
- 真机：`pytest -m siliconflow`；`tests/conftest.py` 对 `@pytest.mark.siliconflow` **默认 skip**，避免 CI 误打外网。

### 决策记录

- **`decisions_log`：`D-ETL-010-M1`**

---

## M2 — 预算、策略矩阵、可观测

### `route_strategy` / `route_strategy.json`

内置默认与仓库 JSON 均支持 **`budgets`**：

| 字段 | 含义 |
|------|------|
| `max_classifier_calls_per_submission` | 单次 `extract_qualification_bundle` 内最多 **分类器** 调用次数；`null`/缺省 = 不限制 |
| `max_vlm_calls_per_submission` | 同上，**VLM** 外呼次数 |

超限行为：

- 分类器：不调用模型，保留路径/OCR 结果；`warnings` 含 **`route_budget_exhausted:classifier`**。
- VLM：不发起该步外呼；多文档路径走 **占位 structured** 并 **`route_budget_exhausted:vlm`**；执照路径在需 VLM 时返回 **`ETL_EXTRACT_FAILED`**（**不**用 Stub 伪造执照），details 含 `route_budget_exhausted:vlm`。

覆盖：`extract_business_license`、`extract_document_structured`（bundle）、`parse_financial_statement_xlsx` 的 VLM 回退。

单测：`tests/etl/test_f_etl_010_budget.py`。

### `optional_context` × `fill_missing` / `override`

契约：`workspace/contract_docs/optional_context_schema.json` 可选字段：

- `visual_classifier_mode`：`fill_missing` | `override`
- `visual_classifier_min_confidence`：`0`～`1`

**优先级矩阵**见 **`decisions_log`：`D-ETL-010-M2`**（请求字段与 `SPECAUDIT_CLASSIFIER_*` env 的组合表）。

ETL 入口：`extract_qualification_bundle(..., optional_context=dict | None)`。  
Web：`multipart` 在解压 zip **前**校验并传入；JSON `SkillAuditRequest` 使用已校验的 `OptionalContext.model_dump(exclude_none=True)`。  
OpenClaw：`audit_agent_qualifications` 同步传入。

### 可观测

- **`extraction_record`** 可选：`hint_provenance`、`route_confidence`（见 `extraction_record.schema.json`）。
- **`warnings`**：`etl_model_meta:vlm=<model_id>`、`etl_model_meta:classifier=<model_id>`（仅模型名，长度截断见 D-ETL-010-M2）。

### 决策记录

- **`decisions_log`：`D-ETL-010-M2`**

---

## Contract / 文档

- 环境变量、预算、策略矩阵：**`D-ETL-010-M1`**、**`D-ETL-010-M2`**。  
- 仓库内 **禁止** 真实 API Key。

## Code anchors

- `src/specaudit/etl/vlm_factory.py`、`classifier_factory.py`
- `src/specaudit/etl/route_strategy.py`、`route_strategy.json`
- `src/specaudit/etl/submission_budget.py`
- `src/specaudit/etl/bundle.py`、`visual_routing.py`
- `src/specaudit/web/routes/audit.py`、`openclaw_skill/audit.py`
- `src/specaudit/reasoning/models.py`（`OptionalContext`）

## Tests

```bash
pytest tests/etl
ruff check src tests
```

## Status

**实现已落地（M1+M2）** — Integrator 须在 **F-ETL-013** 验收后标 done，并更新 Topology Gate 证据（见 `features.json`）。
