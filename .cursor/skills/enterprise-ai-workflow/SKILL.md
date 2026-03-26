---
name: enterprise-ai-workflow
description: Executes an enterprise AI-native engineering workflow with context-closure, contract-first delivery, multi-agent orchestration, and distribution handoff. Use when the user asks for enterprise templates, multi-agent process design, task distribution, integration gating, or standardized delivery across modules.
---

# Enterprise AI Workflow

## Quick Start

When this skill is triggered:

1. Ensure project assets exist (or create from template):
   - `tech_stack.yaml`
   - `context_map.json`
   - `features.json`
   - `contract_docs/`
   - `decisions_log.md`
2. Split work by module boundaries in `context_map.json`.
3. Enforce contract-first and context-closure delivery.
4. Apply quality gates before integration, including Topology Gate evidence checks.
5. Produce structured handoff outputs.

## Workflow

### Phase 1: Planning (Architect)

- Lock architecture and contract baseline.
- Define module boundaries and owned paths.
- Write DoD and risks into `features.json`.

### Phase 2: Execution (Feature Unit)

- Restrict edits to module-owned paths.
- Implement + test + docs in one session.
- Sync contract/docs whenever API changes.
- Run module-level Topology Gate before handoff.
- Attach `gate_decision`, `policy_version`, `decision_reason`, and artifact paths.

### Phase 3: Integration (Integrator)

- Validate cross-module contract consistency.
- Run integration/regression checks.
- Run integration-level Topology Gate before merge.
- If `gate_decision=block`, stop merge and route back to original Feature Unit.
- Return failures to original Feature Unit; do not hotfix in integration.

### Phase 4: Handoff

- Update `decisions_log.md` and feature statuses.
- Output merge sequence, risks, rollback notes.

## Quality Gates

Do not mark task as complete unless:

- changed-scope tests pass
- lint/typecheck pass if enabled
- contract/doc sync completed
- integration checks pass for merged scope
- topology gate evidence exists (`gate_decision`/`policy_version`/`decision_reason`)

## Output Templates

Use this structure for delivery:

```markdown
## Delivery Report
- Feature ID:
- Module:
- Changed files:
- Contract updates:
- Test results:
- Topology gate decision:
- Policy version:
- Decision reason:
- Artifacts:
- Risks:
- Next integration steps:
```

Use this structure for integration:

```markdown
## Integration Report
- Overall result: pass/fail
- Gate decision summary:
- Conflict list:
- Rollback points:
- Merge order:
- Regression checklist:
```

## Additional Resources

- **SpecAudit** 仓库内阅读优先级与路径索引：自仓库根目录阅读 `docs/workflow-canonical.md`（再展开本 Skill 与 `enterprise-ai-workflow-template/`）。
- For SOP details, see [reference.md](reference.md)
- For invocation examples, see [examples.md](examples.md)
