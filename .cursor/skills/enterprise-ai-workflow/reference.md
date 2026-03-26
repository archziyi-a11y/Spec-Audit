# Reference: Enterprise Workflow SOP

## Trigger Conditions

Apply this skill when requests involve:

- enterprise template package
- AI native workflow standards
- multi-agent role definition
- task distribution and integration handoff
- standardization of delivery artifacts

## Required Inputs

- Business goal / feature list
- Existing codebase structure
- Team constraints (timeline, quality baseline)

## Required Outputs

- Updated workflow assets (`tech_stack.yaml`, `context_map.json`, `features.json`)
- Contract definitions (`contract_docs/`)
- Decision trail (`decisions_log.md`)
- Structured reports for feature and integration
- Topology Gate evidence (`gate_decision`, `policy_version`, `decision_reason`, artifacts)

## Distribution Rules

1. Distribute by context boundary, not random file chunks.
2. Each assignment includes:
   - module id
   - owned paths
   - contract section
   - DoD and quality gates
   - topology gate trigger point (module-level before handoff)
3. Reject assignments lacking contract context.

## Integration Rules

1. Integrator validates consistency, does not rewrite feature logic.
2. Integrator runs integration-level Topology Gate before merge.
3. If `gate_decision=block`, failed items are routed back to original owner and merge is denied.
4. During observation window, `warn` can pass only with explicit log and owner acknowledgment.
5. Record observation window fields:
   - `window_start_at`
   - `window_end_at`
   - `window_owner`
6. All exceptions must be logged in `decisions_log.md`.
