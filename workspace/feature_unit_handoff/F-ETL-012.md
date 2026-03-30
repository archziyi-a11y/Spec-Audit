# F-ETL-012 — 会话首条消息（全文复制）

你是 **Feature Unit**，**仅**负责 **`F-ETL-012`**，模块 **`etl`**。

## 硬约束

- 只在 **`src/specaudit/etl/**`、`tests/etl/**`** 内改动；**禁止**改 **`src/specaudit/reasoning/**`** 裁决语义。
- **`features.json` 依赖**：**F-ETL-010**、**F-ETL-006**（以 JSON 为准）。与 **F-ETL-008**（执照字段/路由召回）为 **Integrator 侧联调**，**非** `depends_on_features` 硬依赖（见门禁全景 **§2.5**）。
- **M5 本期 extract 专项范围** 须由 **`decisions_log` D-xx** 与本 handoff **钉死**（默认：**执照** 分支 **云 OCR 优先 → 失败 VLM 回退**；**缓存键**含 **provider + 版本**）。扩展至其它 `document_type` 须在 D-xx **列清单**，避免与 **F-ETL-008** **重复实现** 云 OCR。
- 合并前 **`pytest tests/etl`**、**`ruff check`** 通过；**`docs/api/VLM_INTEGRATION.zh-CN.md` §7** 与实现同步。

## 规格真源（必读顺序）

1. **`workspace/docs/规则保底与LLM增召回-全量实施计划.md`** — §3 **M5**、§4 **M5**、**§8 组 E**。
2. **`docs/api/VLM_INTEGRATION.zh-CN.md`** — **§7**（云 OCR / 回退 / Stub）。
3. **`docs/api/by-feature/F-ETL-012.md`**、**`docs/api/by-feature/F-ETL-008.md`**（分工边界）。
4. 现状：**`bundle.py`** 执照 extract 分支、**`get_cloud_ocr_client()`**（或等价）、错误码 **`contract_docs/error_codes.yaml`**。

## 任务（模块级 WBS）

### W1 — 云 OCR 接线

- **执照（及 D-xx 列明的类型）**：优先走云 OCR；**无 SDK / 不可用** 时 **Stub 行为** 与 **文档** 一致（§4 M5）。
- 失败原因可诊断（warnings / `error_envelope` / 日志，与现有 ETL 形态兼容）。

### W2 — VLM 回退

- 云 OCR 失败或空结果时 **回退 VLM**（与 **F-ETL-010** 网关配置一致）；**不**引入与 Reasoning 冲突的伪造字段。

### W3 — 缓存键

- **缓存键**包含 **provider** 与 **版本**（或等价版本标识），避免混缓存（§4 M5）。

### W4 — 与 F-ETL-008 联调（Integrator）

- 验收：**味之轩等黄金包**上 **`business_license.structured`** 与 **F-ETL-008 DoD** 不打架；若有重叠（例如都做了云 OCR），以 **D-xx** 裁剪职责。

### W5 — 文档与登记

- **`docs/api/by-feature/F-ETL-012.md`** + **`VLM_INTEGRATION.zh-CN.md` §7**。
- **`workspace/decisions_log.md`**：**D-ETL-012**（专项范围、缓存键格式、与 008 边界）。

### W6 — Topology Gate（Integrator）

- 标 **`done`** 时补齐 **`topology_gate_evidence`**。

## 验收矩阵（最低线）

| ID | 场景 | 期望 |
|----|------|------|
| C1 | 云 OCR 可用 | 执照路径可走通 **云 OCR 优先**；warnings 或 structured 可观测 primary 路径 |
| C2 | 云 OCR 不可用 | **Stub** 与文档一致；**回退 VLM** 可走通或有明确降级 |
| C3 | 缓存 | 换 provider/版本 **不**误用旧缓存（键设计验证，单测或文档化步骤） |

## 非目标（本期默认不做，除非 D-xx 扩展）

- 全 `document_type` 一律云 OCR（与 **008/012 分工** 冲突时以 D-xx 为准）。

## 依赖

- **F-ETL-010**、**F-ETL-006**（`features.json`）。**F-ETL-008**：联调，非硬依赖。

## 与通用 Prompt 的配合

1. **`docs/api/FEATURE_UNIT_PROMPT.md`** → **`F-ETL-012`**
2. **`feature-unit.prompt.md`** → **`[MODULE_ID]`** = **`etl`**

## 文档清单

| 文档 | 动作 |
|------|------|
| `docs/api/by-feature/F-ETL-012.md` | 交付记录 |
| `docs/api/VLM_INTEGRATION.zh-CN.md` | §7 同步 |
| `contract_docs/error_codes.yaml` | 若有新子码 |
| `workspace/decisions_log.md` | **D-ETL-012** |

---

## 交付报告（可复制给 Integrator）

- **Feature ID**: `F-ETL-012`
- **M5 专项范围（D-xx）**: **`D-ETL-012`** — 执照 / 身份证 / 不动产权证云 OCR 分支；Stub 时 VLM 回退；缓存 namespace 见 decisions_log。
- **与 F-ETL-008 分工**: **008** 负责 `finalize_business_license_structured` 与路由期限召回；**012** 负责 `cloud_ocr` 工厂、`bundle` 云 OCR 优先链路与 `ocr_cache` namespace，不重复封装 SDK。
- **实现摘要**: `ocr_cache` 支持 `namespace`（`aliyun:ocr-api20210707:{endpoint}` + 可选 `SPECAUDIT_ALIYUN_OCR_CACHE_BUMP`）；`bundle` 在结构化云 OCR 与 Route 通用 OCR 缓存读写传入 namespace；`AliyunStructuredOcrClient` / `AliyunGeneralOcrClient` 实现 `ocr_cache_namespace()`。
- **测试**: `pytest tests/etl` — **48 passed, 2 skipped**（含 `test_f_etl_012_cloud_ocr_cache`）。
- **Topology Gate（Integrator 已收口）**: `gate_decision=pass`，`run_id=eadb5ffc-3902-48ef-a0eb-392189a6c59a`；`reports/topology-gate-result.json` / `.sarif` / `metrics/`；**`features.json` 中 F-ETL-012** 已 **done**。
