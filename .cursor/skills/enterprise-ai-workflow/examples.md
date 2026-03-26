# Examples

## Example 1: Initialize enterprise workflow

User request:
`请按企业版 AI 原生流程初始化这个项目，包括角色、分发和验收。`

Expected behavior:

1. Create or update project assets (`tech_stack.yaml`, `context_map.json`, `features.json`).
2. Draft `contract_docs/` baseline.
3. Generate role-specific prompts and SOP references.
4. Return a phased execution plan with quality gates.

## Example 2: Feature distribution

User request:
`把支付和订单拆给两个 Feature Unit，并给我集成顺序。`

Expected behavior:

1. Read module boundaries from `context_map.json`.
2. Generate two assignments with owned paths + contracts + DoD.
3. Include module-level Topology Gate requirement before handoff.
4. Provide integration order and failure return policy.

## Example 3: Integration review

User request:
`两个模块都做完了，按企业流程做集成验收。`

Expected behavior:

1. Verify contract sync and test outputs.
2. Run integration checklist and Topology Gate.
3. If `gate_decision=block`, reject merge and route back to original Feature Unit.
4. Produce integration report and rollback points.

## Example 4: Gate failure return loop

User request:
`集成时 gate_decision=block 了，按企业流程处理并给回流单。`

Expected behavior:

1. Stop merge immediately and keep Integrator read-only on feature logic.
2. Generate return package with:
   - failure reason
   - minimal fix scope
   - re-test conditions
   - gate evidence (`policy_version`, `decision_reason`)
3. Route task back to the original Feature Unit owner.
