# F-ETL-009 — 会话首条消息（全文复制）

你是 **Feature Unit**，**仅**负责 **`F-ETL-009`**，模块 **`etl`**（实现文件位于 **`specaudit.reasoning`** 包内的 **ETL→审核映射**，以 `features.json` 与本 handoff 为准）。

## 硬约束

- **主改动面**：**`src/specaudit/reasoning/etl_error_mapping.py`**（**`map_etl_error_to_audit_result`**）；**`workspace/contract_docs/error_codes.yaml`**、**`workspace/contract_docs/audit_result_schema.json`**（若扩展 **`details`** 或多条 **`hard_missing`** 形状）。
- **测试**：**`tests/reasoning/**`**（与 `features.json` quality_gates 一致）；必要时 **`tests/web/**`** 补 HTTP 层映射回归。
- **禁止**：为凑条数 **伪造** 业务缺件；多条款须来自 **真实 `ErrorEnvelope`/ETL 诊断**（多文件、多阶段、或 `details` 已有结构）。**禁止**在无任务书时改 **`bundle_rules` / `license_rules`**。
- 合并前 **`pytest tests/reasoning`**（及触及的 web 测）、**`ruff check`** 通过。

## 规格真源（必读顺序）

1. **`workspace/docs/门禁缺件全景愿景-分期与Feature.md`** — §2 期 **3**、§3 **F-ETL-009 DoD**。
2. **`workspace/docs/规则保底与LLM增召回-全量实施计划.md`** — **M4**、**§2.5**（建议在 Route/Extract 主干稳定后改映射表）。
3. **`docs/api/by-feature/F-ETL-009.md`**、**`contract_docs/error_codes.yaml`**。

## 任务（模块级 WBS）

### W1 — 现状盘点

- 列出 **`map_etl_error_to_audit_result`** 每个 **`ETL_*` 分支**返回的 **`hard_missing` 条数、`verdict`、`details` 形态**。
- 对照 **`ErrorEnvelope`**（`code`、`message`、`details`）在 **多文件 / 批量失败** 时是否已有可映射的 **列表型** 信息（若有则映射；若无则 **仅** 扩展 `details` 结构 + 文档，不硬造多条假 `HardMissingItem`）。

### W2 — 多原因 / 结构化 `details`

- 落实 §3 DoD：**至少一种** `ETL_*` 路径下 **`len(hard_missing) > 1`** **或** **`details` 内可文档化的子原因列表**（与 **OpenAPI / schema** 一致）。
- **向后兼容**：旧客户端仅看 **`hard_missing[0]`** 时行为可接受，或 **D-xx** 声明破坏性与迁移。

### W3 — 契约与 OpenAPI

- 更新 **`audit_result_schema.json`**（`HardMissingItem.details` 等）；**`docs/api/openapi.yaml`** 删除「仅一条」歧义描述。
- **`error_codes.yaml`**：若新增子码或 `details` 约定，同步注释与枚举。

### W4 — 测试

- 新增或扩展：**`tests/reasoning/test_f_etl_009.py`**（或并入现有 etl 映射测）— 覆盖 **选定 ETL 码** 的 **多条 `hard_missing`** 或 **结构化 `details`**。
- 若有 web 层组装 **`ErrorEnvelope`**，补 **端到端或 handler** 级断言。

### W5 — 文档与留痕

- **`docs/api/by-feature/F-ETL-009.md`**：示例 JSON 路径（可选 **`docs/api/examples/`**）。
- **`workspace/decisions_log.md`**：**D-ETL-009**（选用码、条数策略、兼容策略）。

### W6 — `features.json` 与 Topology Gate（Integrator 可代劳）

- 标 **`done`** 时补齐 **`topology_gate_evidence`**。

## 验收矩阵（最低线）

| ID | 场景 | 期望 |
|----|------|------|
| M1 | 选定 **`ETL_*` 码**（如多文件失败聚合，或 `details` 含列表） | **`hard_missing.length >= 2`** **或** **`details`** 含 **schema 文档化** 的多子项结构；**OpenAPI 无歧义** |
| M2 | 未改动的旧码路径 | **`pytest`** 既有用例 **仍通过**（或 **D-xx** 登记有意变更并更新测） |

## 非目标（本期不做）

- **Reasoning 正常路径** `hard_missing`「列全」（属 **F-RSN-011 / F-RSN-012**）。
- **所有** ETL 码一次改完；本期 **至少一种** 路径达标即可，其余可列后续 Feature。

## 依赖

- **F-ETL-002**（错误契约基线，主干已 **done**）。

## 与通用 Prompt 的配合

1. **`docs/api/FEATURE_UNIT_PROMPT.md`** → Feature ID **`F-ETL-009`**
2. **`enterprise-ai-workflow-template/prompts/feature-unit.prompt.md`** → **`[MODULE_ID]`** = **`etl`**（实现跨包时仍在会话中自洽说明）

## 文档清单

| 文档 | 动作 |
|------|------|
| `docs/api/by-feature/F-ETL-009.md` | 与实现对齐 |
| `contract_docs/error_codes.yaml` | 同步 |
| `contract_docs/audit_result_schema.json` | 若扩展 details / 数组语义 |
| `docs/api/openapi.yaml` | Integrator 合并 |

---

## 交付报告（可复制给 Integrator）

- **Feature ID**: `F-ETL-009`
- **规格真源**: `workspace/docs/门禁缺件全景愿景-分期与Feature.md` §3 F-ETL-009
- **实现摘要**: `details.etl_per_file_errors`（≥2 条有效子项）时，`ETL_EXTRACT_FAILED` / `ETL_VLM_TIMEOUT` / `ETL_PAYLOAD_UNREADABLE` / 未知码展开为多条 `hard_missing`；首条 `details` 含完整 `etl_per_file_errors` 列表（**D-ETL-009**）
- **decisions_log**: **D-ETL-009**
- **契约**: `error_codes.yaml`、`audit_result_schema.json`、`docs/api/openapi.yaml`
- **文档**: `docs/api/by-feature/F-ETL-009.md`
- **测试**: `pytest tests/reasoning` — 54 passed（含 `tests/reasoning/test_f_etl_009.py`）
- **Topology Gate**: `gate_decision=pass`，`run_id=eac217e7-54fb-49c3-ad19-8349bd14c39e`（Integrator 重跑后与 `reports/topology-gate-result.json` 一致），`sarif` / `metrics` 同目录；**`by_feature_doc`**: `docs/api/by-feature/F-ETL-009.md`
