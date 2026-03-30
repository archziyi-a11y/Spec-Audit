# F-WEB-005 — 会话首条消息（全文复制）

你是 **Feature Unit**，**仅**负责 **`F-WEB-005`**，模块 **`web`**（若含前端，在 **`frontend/**`** 内改动须与 Integrator 协调，避免与 openapi 漂移）。

## 硬约束

- **Web/API 主改动面**：**`src/specaudit/web/**`、`tests/web/**`**；契约以 **`workspace/contract_docs/qualification_submission.schema.json`** 与 **`docs/api/openapi.yaml`** 为准（`features.json` quality_gates 已列）。
- **per-file** **`document_type_hint`** / **`source_hint`** 须与 schema **字段级一致**；**禁止**静默忽略客户端传入 hint（除非 D-xx 明确废弃路径）。
- **安全**：若 **公开 API** 允许写 hint，须 **鉴权**（策略由产品定，写入 **`decisions_log`**）；**禁止**未鉴权任意篡改类型 hint 导致审核绕过。
- **全量计划 §3 M6 可选**「审核台 **Top-3 + 一键确认**」若 **本期不做**：须在 **`docs/api/by-feature/F-WEB-005.md`** 与 **`decisions_log` 显式 defer**（与 `features.json` dod 一致），避免口径歧义。
- 合并前 **`pytest tests/web`**、**`ruff check`**（触及路径）通过。

## 规格真源（必读顺序）

1. **`workspace/docs/规则保底与LLM增召回-全量实施计划.md`** — §3 **M6**、§4 **M6**、**§8 组 F**。
2. **`workspace/contract_docs/qualification_submission.schema.json`**
3. **`docs/api/openapi.yaml`**
4. **`docs/api/by-feature/F-WEB-005.md`**
5. **`F-WEB-004`**（zip 路径 hint）— 与本 Feature **互补**：004 偏 zip 内推断，005 偏 **显式提交**。

## 任务（模块级 WBS）

### W1 — 契约与解析

- 确认 **`QualificationSubmission.files[]`** 已支持（或扩展）**`document_type_hint` / `source_hint`**；与 **ETL 入口**（multipart/zip 解析）对齐，**不**破坏 **F-WEB-001** 既有 POV。

### W2 — HTTP / OpenAPI

- **OpenAPI** 描述与实现一致（字段、必填性、示例）；Integrator 可分批合并主 yaml。

### W3 — 前端或文档（二选一或组合）

- **前端**：人工补标 UI 或 Skill 调用示例；**或** **仅 API + RUNBOOK**（若产品接受 M6「前端或 API」最小交付）。
- **可选 Top-3 UI**：若 defer，写清 **后续 Feature 或 Phase**。

### W4 — 测试

- **`tests/web/**`**：至少覆盖「带 hint 的 submission → ETL 可见 hint」的 **集成级** 或 **handler 级** 用例（与仓库惯例一致）。

### W5 — 文档与登记

- **`docs/api/by-feature/F-WEB-005.md`**
- **`workspace/decisions_log.md`**：**D-WEB-005**（鉴权策略、defer 项）

### W6 — Topology Gate（Integrator）

- 标 **`done`** 时补齐 **`topology_gate_evidence`**。

## 验收矩阵（最低线）

| ID | 场景 | 期望 |
|----|------|------|
| H1 | 请求体带 per-file `document_type_hint` | ETL/Route 侧可观测（与 004 zip 规则优先级由 **D-xx** 钉死） |
| H2 | OpenAPI | 与 schema **无歧义** |
| H3 | 未鉴权写 hint（若 API 公开） | **拒绝**或 **忽略**行为符合产品与 D-xx |

## 非目标（除非产品签）

- 替代 **F-ETL-011** 多候选路由；hint 仅 **辅助**，**不**推翻 Reasoning 真源。

## 依赖

- **F-WEB-001**、**F-WEB-004**（`features.json`）。建议路由主干 **F-ETL-011** 合并后再大改 UI，减少返工。

## 与通用 Prompt 的配合

1. **`docs/api/FEATURE_UNIT_PROMPT.md`** → **`F-WEB-005`**
2. **`feature-unit.prompt.md`** → **`[MODULE_ID]`** = **`web`**

## 文档清单

| 文档 | 动作 |
|------|------|
| `docs/api/by-feature/F-WEB-005.md` | 填满 |
| `docs/api/openapi.yaml` | Integrator 合并 |
| `qualification_submission.schema.json` | 若扩展字段 |
| `workspace/decisions_log.md` | **D-WEB-005** |

---

## 交付报告（可复制给 Integrator）

- **Feature ID**: `F-WEB-005`
- **鉴权策略**: POV 无应用内鉴权；hint 经 Pydantic 校验后透传；公网须网关鉴权（**D-WEB-005**）
- **Top-3 UI**: **defer**（**D-WEB-005**）
- **实现摘要**: `SkillDocumentItem` 增加可选 `document_type_hint` / `source_hint`；`skill_submission_build` 与 web/OpenClaw 共用；OpenAPI + `openclaw_skill_surface.yaml` 已对齐
- **测试**（本地）: `pytest tests/web` — **12 passed**（含 **`test_f_web_005_json_hints.py`**）；`pytest tests/openclaw_skill` — **12 passed**
- **Topology Gate（Integrator 已收口）**: `gate_decision=pass`，`run_id=8a070b76-ccee-41b1-a095-f9ea9744670a`；`reports/topology-gate-result.json` / `.sarif` / `metrics/`；**`features.json` 中 F-WEB-005** 已 **done**
