# F-WEB-005 — per-file hint / 人工补标通道

## Summary

**M6**：在 **QualificationSubmission** 链路暴露 per-file **`document_type_hint`** / **`source_hint`**（Skill 或人工补录 UI）；与契约、OpenAPI 一致；**安全**：POV 与 **D-WEB-005** 一致（本地/内网信任域，hint 校验后透传；公网须网关鉴权）。

**真源**：`workspace/docs/规则保底与LLM增召回-全量实施计划.md` §3 **M6**、§4 **M6 — F-WEB-005**。  
**Handoff**：`workspace/feature_unit_handoff/F-WEB-005.md`

## 实现说明

| 入口 | 行为 |
|------|------|
| `POST /v1/audit/qualifications` + `application/json` | `documents[]` 支持可选 `document_type_hint`、`source_hint`；与 `qualification_submission.schema.json` 语义一致 |
| 未传 `source_hint` | 服务端默认 **`json`**，表示来自本 JSON 端点（可观测来源） |
| `audit_agent_qualifications`（OpenClaw） | 与 HTTP 共用 **`specaudit.skill_submission_build.build_qualification_submission_from_skill_documents`**，避免与 web 漂移 |
| Multipart **zip**（F-WEB-004） | 路径 hint 由 **`zip_import`** 生成（`source_hint: zip`）；与 JSON 入口 **互斥**，同一请求不混用 |

## Contract（须同步实现）

- `workspace/contract_docs/qualification_submission.schema.json`
- `docs/api/openapi.yaml`（`SkillDocumentItem`）
- `workspace/contract_docs/openclaw_skill_surface.yaml`（`entry.request.documents.items`）

## Code anchors

- `src/specaudit/skill_submission_build.py`
- `src/specaudit/web/models.py` — `SkillDocumentItem`
- `src/specaudit/web/routes/audit.py` — JSON → submission
- `src/specaudit/openclaw_skill/skill_request.py` / `audit.py` — Skill 同构

## Tests

- `tests/web/test_f_web_005_json_hints.py`
- `pytest tests/web/**`（`features.json` quality_gates）

## 可选 UI：审核台 Top-3 + 一键确认

**本期 defer**（与全量计划 §3 M6 **可选项**一致；见 **`decisions_log.md` — D-WEB-005**）。后续 Feature/Phase 若实现，仅影响**下一次提交**的 hint，不直接改 Reasoning 真源。

## Status

**done（实现）** — JSON/Skill 路径 per-file hint 已接通 ETL；**Topology Gate 证据**与 **`features.json` status** 由 Integrator 在合并/标 done 时补齐。
