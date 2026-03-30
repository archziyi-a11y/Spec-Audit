# F-ETL-008 — 会话首条消息（全文复制）

你是 **Feature Unit**，**仅**负责 **`F-ETL-008`**，模块 **`etl`**。

## 硬约束

- 只在 **`src/specaudit/etl/**`、`tests/etl/**`** 内改动；**禁止**在 **`src/specaudit/reasoning/**`** 内改规则裁决语义（缺件/过期仍由 Reasoning 判）。
- 契约同步：**`workspace/contract_docs/qualification_bundle.schema.json`**（`business_license` / `structured` 形状）；若新增字段或枚举，经 **`decisions_log`** 并跑 schema 对齐。
- 合并前 **`pytest tests/etl`**、**`ruff check`**（触及路径）通过。

## 规格真源（必读顺序）

1. **`workspace/docs/门禁缺件全景愿景-分期与Feature.md`** — §2 期 **2**、§3 **F-ETL-008 DoD**。
2. **`workspace/docs/规则保底与LLM增召回-全量实施计划.md`** — **M4** 与 ETL 召回叙事；**§2.5**（建议在 **F-ETL-011** 主干上验收黄金包）。
3. **`docs/api/by-feature/F-ETL-008.md`**、**`docs/api/by-feature/F-ETL-006.md`** — 006 为 M2 基线；008 为 **期2 专项扩展**，冲突以 **`decisions_log`** 为准。

## 任务（模块级 WBS）

### W1 — 基线与黄金包口径

- 选定 **味之轩**（或 `decisions_log` 指定）黄金包；记录 **inspect** / **`POST /v1/audit/qualifications`** 链路上 **当前** `business_license.structured.valid_until`（或等价字段）**空率**。
- 在 **`bundle.py` Route/Extract**、**`extract_license`**（或仓库当前执照路径）标注 **早退点 / 回退路径**（云 OCR、VLM、结构化规范化）。

### W2 — 召回实现

- 落实 §3 DoD：**`valid_until`/营业期限** 稳定进入 **`structured`**，或 **与 `license_rules` 一致的「无固定期限/长期」语义**（字段名以 schema + `license_rules` 解析为准）。
- **Route**：在材料包 **路径/内容** 可判场景下提高 **`document_type=business_license`** 命中（与 **F-ETL-007**、**F-WEB-004** 互补，避免重复造轮子）。

### W3 — 测试

- **`tests/etl/**`**：新增或扩展用例，覆盖 **执照命中 + 期限字段非空**（或 **文档化长期语义**）的 **最小夹具**；禁止仅依赖不可复现的外网。
- 可选：与 Integrator 约定 **一次** 黄金包 inspect 截图/JSON 片段归档路径（**不含密钥**）。

### W4 — 契约与文档

- 更新 **`docs/api/by-feature/F-ETL-008.md`**（交付记录、命令、与 006 关系）。
- **`workspace/decisions_log.md`**：**D-ETL-008**（黄金包 ID、字段映射、与 006 边界）。

### W5 — `features.json` 与 Topology Gate（Integrator 可代劳）

- 标 **`done`** 时补齐 **`topology_gate_evidence`**、**`by_feature_doc`**。

## 验收矩阵（最低线）

| ID | 场景 | 期望 |
|----|------|------|
| E1 | 约定黄金包（味之轩类）执照页 | **`business_license.structured`** 中 **`valid_until`**（或 D-xx 等价字段）**非空** 或 **明确长期语义**，且 Reasoning **不再**因「未抽取到期限」单独报 **`MISSING_VALID_UNTIL`**（若材料本身有期限） |
| E2 | 单元/夹具：Route 曾落 **unknown** 的样本 | **`document_type`** 可为 **`business_license`**（在 D-xx 约定输入下） |

## 非目标（本期不做）

- **F-RSN-012**（无执照时包级缺类编排）。
- **F-ETL-012** 全量云 OCR 双阶段（M5）；008 可做 **局部** 与 012 兼容的接线，但 **勿** 把 M5 scope 并入本期 unless Architect 合并 Feature。

## 依赖

- **F-ETL-005**、**F-ETL-006**、**F-ETL-007**（主干已 **done**）。
- **Integrator 建议**：在 **F-ETL-011** 合并后重跑黄金包（门禁全景 **§2.5**）。

## 与通用 Prompt 的配合

1. **`docs/api/FEATURE_UNIT_PROMPT.md`** → Feature ID **`F-ETL-008`**
2. **`enterprise-ai-workflow-template/prompts/feature-unit.prompt.md`** → **`[MODULE_ID]`** = **`etl`**

## 文档清单

| 文档 | 动作 |
|------|------|
| `docs/api/by-feature/F-ETL-008.md` | 填满交付记录与验收命令 |
| `workspace/decisions_log.md` | **D-ETL-008** |
| `workspace/contract_docs/qualification_bundle.schema.json` | 若 structured 形状扩展 |

---

## 交付报告（可复制给 Integrator）

- **Feature ID**: `F-ETL-008`
- **规格真源**: `workspace/docs/门禁缺件全景愿景-分期与Feature.md` §3 F-ETL-008
- **实现摘要**:
  - **`validate_license`**：`extract_valid_until_for_license_rules`、`finalize_business_license_structured`（长期/无固定期限、「至」后片段、中文日期 → `YYYY-MM-DD`）
  - **`bundle._extract_by_route`**：云 OCR 与 VLM 执照成功路径写入前均 **finalize**
  - **`aliyun_ocr`**：`_coalesce_valid_period_from_inner` 合并多键/嵌套（`validToDate`、`validPeriod`、`businessLicenseInfo` 等）
  - **Route**：`route_strategy` 增加 `yyzz`、`biz_license`、`工商`、`主体资质` 等；OCR 含 **「营业期限」** 时增强 `business_license` 倾向
  - **测试**：`tests/etl/test_f_etl_008_valid_until.py`（无外网）
- **decisions_log**: **D-ETL-008**
- **契约**: 未改 `qualification_bundle` 顶层；执照字段仍由 **`business_license_schema`** 约束
- **文档**: `docs/api/by-feature/F-ETL-008.md`
- **测试**（本地）: `pytest tests/etl` — **45 passed，2 skipped**；`ruff check src/specaudit/etl tests/etl` — 通过
- **Topology Gate（Integrator 已收口）**: `run_id=a5bebf56-c42d-4bdb-b214-11a87d0d7ca6`；`reports/topology-gate-result.json` / `.sarif` / `metrics/`；**黄金包 E2E** 仍建议按门禁 **§2.5** 在 **F-ETL-011** 主干上由 Integrator 重跑
