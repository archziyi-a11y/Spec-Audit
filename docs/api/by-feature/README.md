# 按 Feature 拆分的 API 文档补充（Feature Unit 各自撰写）

当 **多个 Feature Unit Agent 并行** 起草对外文档时：**每人只写自己负责的 Feature**，避免互相覆盖 `openapi.yaml` 全文。

## 规则

1. **在会话首条消息中写明**你的 **Feature ID**（如 `F-RSN-002`），且**只**扩展与本 Feature 相关的契约说明与示例。
2. **产出物**（推荐）：
   - 本目录下 **`{FEATURE_ID}.md`**（例如 `F-RSN-002.md`）：说明该 Feature 涉及的 **请求/响应片段**、**错误码**、**前端展示要点**、**示例 JSON 路径**。
   - 可选：`docs/api/examples/` 下带前缀的示例，如 `audit_result.fail-F-RSN-002.json`（命名自定，但须在 `{FEATURE_ID}.md` 中引用）。
3. **不要**在未协调的情况下整文件替换 `docs/api/openapi.yaml` / `frontend-integration.zh-CN.md`；全量合并由 **Integrator** 完成，或单人负责 openapi 时再改主文件。
4. 若你的 Feature **就是** HTTP/Skill 编排（F-SKL-*），可独占编辑主 `openapi.yaml` 的 `paths`，但仍建议在合并前用 **PR/说明** 避免冲突。

## 分工参考（与 `workspace/features.json` 对齐）

| Feature ID | 文档侧重（须在 `{FEATURE_ID}.md` 写清） |
|------------|----------------------------------------|
| **F-ETL-001** | 单文件执照抽取、`business_license` 字段、ETL 侧错误码、VLM/媒体与 `payload_ref` 约定 |
| **F-ETL-002** | `qualification_submission` / `qualification_bundle` / `extraction_record`、`document_type` 枚举、多文件与魔数边界 |
| **F-ETL-003** | Route/Extract、策略与缓存、通用 OCR 路由与 `document_type_hint`；**分发提示词**：`workspace/feature_unit_handoff/F-ETL-003.md` |
| **F-ETL-004** | `financial_statement` + xlsx：字段契约、解析失败与 VLM 兜底语义；**handoff**：`workspace/feature_unit_handoff/F-ETL-004.md` |
| **F-ETL-005** | 味之轩 M1：入 VLM 前图像上限/压缩；**handoff**：`workspace/feature_unit_handoff/F-ETL-005.md` |
| **F-ETL-006** | 味之轩 M2：`business_license` 稳定；**handoff**：`F-ETL-006.md` |
| **F-ETL-007** | 味之轩 M4：Route 降 unknown；**handoff**：`F-ETL-007.md` |
| **F-ETL-013** | **M0**：黄金包 **路由真值表** + 基线指标步骤 + 报告模板（`workspace/data/routing-baseline/`）；**先于 F-ETL-010**；**handoff**：`workspace/feature_unit_handoff/F-ETL-013.md` |
| **F-ETL-008** | 门禁缺件·**C 层**：执照 **`valid_until`/营业期限** 与 **`business_license` 路由**召回（味之轩黄金包）；**handoff**：`workspace/feature_unit_handoff/F-ETL-008.md`；真源：`workspace/docs/门禁缺件全景愿景-分期与Feature.md` §2 期2 |
| **F-ETL-009** | 门禁缺件·**D 层**：`map_etl_error_to_audit_result` **多原因** / 多条 `hard_missing` 或结构化 `details`；**handoff**：`workspace/feature_unit_handoff/F-ETL-009.md`；契约：`contract_docs/error_codes.yaml`、`contract_docs/audit_result_schema.json` |
| **F-ETL-010** | **M1+M2**：硅基流动 / OpenAI 兼容 + VLM·Classifier；**每包调用上限**、`route_strategy`、**策略矩阵**、`hint_provenance`/model_id；**handoff**：`workspace/feature_unit_handoff/F-ETL-010.md`；依赖 **F-ETL-013** |
| **F-ETL-011** | 多候选 + 窄域重排（**M3**）；**handoff**：`workspace/feature_unit_handoff/F-ETL-011.md` |
| **F-ETL-012** | 云 OCR 优先 + VLM 回退（**M5**）；与 **F-ETL-008** Integrator 联调；**handoff**：`workspace/feature_unit_handoff/F-ETL-012.md`；合并顺序见门禁全景 **§2.5** |
| **F-RSN-001** | `reasoning_input` 的 `structured_license` / `etl_error` 分支、`audit_result` 基础形态与映射 |
| **F-RSN-002** | `rule_catalog`、`rule_violations.rule_id`（PLAN-*）、`qualification_bundle` 主路径、`optional_context`（含 `four_flows_strictness`）与 verdict/severity 展示 |
| **F-RSN-003** | 包级 coverage、深抽短路、`hard_missing` 与 ETL 信号对齐；**handoff**：`workspace/feature_unit_handoff/F-RSN-003.md` |
| **F-RSN-004** | §3.4 **契约钉死**（`decisions_log` + `contract_docs`）；**禁止**改 `src/specaudit/reasoning`；**handoff**：`workspace/feature_unit_handoff/F-RSN-004.md`；**两轮分发说明**：`workspace/feature_unit_handoff/PHASE-C-README.md` |
| **F-RSN-005** | 身份证/执照/主体人员（G1/G2）；**handoff**：`workspace/feature_unit_handoff/F-RSN-005.md` |
| **F-RSN-006** | 租赁/产权（G3/G4）；**handoff**：`workspace/feature_unit_handoff/F-RSN-006.md` |
| **F-RSN-007** | 财报/税务时间窗（G5）；**handoff**：`workspace/feature_unit_handoff/F-RSN-007.md` |
| **F-RSN-008** | 四流、两套交易链、hard_missing、产权无有效期兜底；**handoff**：`workspace/feature_unit_handoff/F-RSN-008.md` |
| **F-RSN-009** | 味之轩 M3：身份证两文件/正反与规则；**handoff**：`workspace/feature_unit_handoff/F-RSN-009.md` |
| **F-RSN-010** | P0 门禁与规则分阶段（`optional_context` / `audit_qualification_bundle`）；**handoff**：`workspace/feature_unit_handoff/F-RSN-010.md`；**真源**：`workspace/docs/P0门禁与规则分阶段实施计划.md` |
| **F-RSN-011** | 执照子审核 **收集式** 多 `MISSING_*`（与 F-RSN-010 阶段1 正交）；**handoff**：`workspace/feature_unit_handoff/F-RSN-011.md` |
| **F-RSN-012** | 门禁缺件·**A 层**：无执照时 **`MISSING_BUSINESS_LICENSE` 与包级 `MISSING_DOC_TYPE_*` 合并**；`p0_gate` 下仍成立；**handoff**：`workspace/feature_unit_handoff/F-RSN-012.md`；真源：`workspace/docs/门禁缺件全景愿景-分期与Feature.md` §3、**§2.5** 合并顺序 |
| **F-RSN-013** | **可选期4**（**P3**，产品门控）：阶段 2 不跑满时的跨类型缺类提示；**handoff**：`workspace/feature_unit_handoff/F-RSN-013.md` |
| **F-WEB-001** | FastAPI POV、multipart、zip、与 openapi 对齐 |
| **F-WEB-002** | 味之轩（或夹具）端到端回归命令与期望、阶段 D 稳定性；**handoff**：`workspace/feature_unit_handoff/F-WEB-002.md` |
| **F-WEB-003** | 味之轩 M5：HTTP 与 inspect 对照基线；**handoff**：`workspace/feature_unit_handoff/F-WEB-003.md`；**前端 POV 增量**见 **`frontend-integration.zh-CN.md` §6.8** |
| **F-WEB-004** | 味之轩 M4：`zip_import` 路径 hint；**handoff**：`workspace/feature_unit_handoff/F-WEB-004.md` |
| **F-WEB-005** | **M6**：per-file **`document_type_hint` / `source_hint`**（Skill 或人工补标）；契约 **`contract_docs/qualification_submission.schema.json`**、**`docs/api/openapi.yaml`**；**handoff**：`workspace/feature_unit_handoff/F-WEB-005.md` |
| **F-SKL-001** | Skill 包、`openclaw_skill_surface`、**复用 web 编排**（D-POV-011）；**handoff**：`workspace/feature_unit_handoff/F-SKL-001.md` |
| **F-SKL-002** | 目录→submission、WeDrive、与 F-ETL-003/004 兼容；**handoff**：`workspace/feature_unit_handoff/F-SKL-002.md` |

Integrator：将 `by-feature/*.md` 与示例并入 `openapi.yaml`、`frontend-integration.zh-CN.md`，并统一 `info.version`。
