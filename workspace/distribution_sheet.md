# Distribution Sheet — SpecAudit POV

**契约基线**：`CONTRACT_BASELINE_POV_2026-03-25`（`decisions_log.md` D-POV-007）

## Assignment A — ETL 执照 POV（Feature Unit）

- **Feature ID**: F-ETL-001
- **Module ID**: etl
- **Owner Role**: Feature Unit
- **Owned Paths**: `src/specaudit/etl/**`, `tests/etl/**`
- **Contract Sections**: `workspace/contract_docs/business_license_schema.json`, `error_envelope.schema.json`, `error_codes.yaml`, `qualification-pipeline.yaml`（ETL 段）
- **DoD / Quality Gates**: 见 `features.json` F-ETL-001（含 `quality_gates`、`trigger_scope`）
- **Due**: _可与 B 并行_

## Assignment B — Reasoning 执照 POV（Feature Unit）

- **Feature ID**: F-RSN-001
- **Module ID**: reasoning
- **Owner Role**: Feature Unit
- **Owned Paths**: `src/specaudit/reasoning/**`, `tests/reasoning/**`
- **Contract Sections**: `workspace/contract_docs/audit_result_schema.json`, `reasoning_input.schema.json`, `optional_context_schema.json`, `error_envelope.schema.json`, `error_codes.yaml`, `rule_catalog.yaml`, `qualification-pipeline.yaml`（Reasoning 段）
- **DoD / Quality Gates**: 见 `features.json` F-RSN-001
- **Due**: _可与 A 并行_

## Assignment C — OpenClaw Skill 最小集成（Integrator）

- **Feature ID**: F-SKL-001
- **Module ID**: openclaw_skill
- **Owner Role**: Integrator（可拆子任务给 Feature Unit，合并口径统一）
- **Owned Paths**: `src/specaudit/openclaw_skill/**`, `tests/openclaw_skill/**`
- **Contract Sections**: `workspace/contract_docs/openclaw_skill_surface.yaml`, `error_envelope.schema.json`, `error_codes.yaml`, `audit_result_schema.json`, `qualification-pipeline.yaml`（端到端）
- **DoD / Quality Gates**: 见 `features.json` F-SKL-001（集成级 Topology 见 D-POV-006）
- **Due**: _依赖 A、B 可调用接口_

## Assignment D — ETL 材料包全量（Feature Unit）

- **Feature ID**: F-ETL-002
- **Module ID**: etl
- **Contract Sections**: `qualification_submission.schema.json`, `qualification_bundle.schema.json`, `extraction_record.schema.json`, `rule_catalog.yaml`, `error_envelope.schema.json`, `qualification-pipeline.yaml`
- **DoD / Quality Gates**: 见 `features.json` F-ETL-002
- **Due**: _在 A 完成后迭代_

## Assignment E — Reasoning rule_catalog 全量（Feature Unit）

- **Feature ID**: F-RSN-002
- **Module ID**: reasoning
- **Contract Sections**: `rule_catalog.yaml`, `reasoning_input.schema.json`, `qualification_bundle.schema.json`, `audit_result_schema.json`, `optional_context_schema.json`, `qualification-pipeline.yaml`
- **DoD / Quality Gates**: 见 `features.json` F-RSN-002
- **Due**: _建议 D 与 bundle 路径可用后集中验收_

## Assignment F — Skill 材料包与 WeDrive（Integrator）

- **Feature ID**: F-SKL-002
- **Module ID**: openclaw_skill
- **Contract Sections**: `qualification_submission.schema.json`, `openclaw_skill_surface.yaml`, `error_envelope.schema.json`, `error_codes.yaml`, `qualification-pipeline.yaml`
- **DoD / Quality Gates**: 见 `features.json` F-SKL-002
- **Due**: _依赖 D/E 或等价联调节点_

## Integrator Precheck

- [x] 各 Assignment 均引用具体 contract 文件路径（本表 + `features.json`）
- [x] `owned_paths` 不重叠；跨模块变更先改契约并记 `decisions_log`
- [x] DoD 与 Topology Gate 产物路径明确（`workspace/reports/`）
- [x] 阶段二环境自检完成（`integration_checklist.md` 阶段二勾选项）
