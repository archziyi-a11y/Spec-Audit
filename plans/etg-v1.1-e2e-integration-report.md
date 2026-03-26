# ETG v1.1 E2E Integration Report

## Scope

- Workflow path: Architect -> Feature Unit -> Integrator
- Gate scope: integration-level rehearsal using `fixtures/plan_trees/mixed_structural.json`
- Purpose: validate that `block` decision triggers merge stop and return loop

## Evidence Artifacts

- `h:\郭子仪\Documents\data\topology_assets_pack_20260316_163932 copy\reports\topology-gate-result.json`
- `h:\郭子仪\Documents\data\topology_assets_pack_20260316_163932 copy\reports\topology-gate.sarif`
- `h:\郭子仪\Documents\data\topology_assets_pack_20260316_163932 copy\reports\metrics\topology-gate-metrics.json`
- `h:\郭子仪\Documents\data\topology_assets_pack_20260316_163932 copy\reports\fixture-matrix-summary.json`

## Gate Decision Evidence

- `gate_decision`: `block`
- `policy_version`: `1.1.0`
- `decision_reason`: `new_max(0.900) >= warn_lt(0.800)`
- Severity: `0.9`

## Violations Summary

- `dangling_reference` (severity 0.9)
- `orphaned_tasks` (severity 0.3)
- `level_inconsistency` (severity 0.4)

## Integration Outcome

- Result: **not passed**
- Merge action: **denied**
- Return action: route fix tasks back to original Feature Unit owner

## Return Package (for Feature Unit)

- Failure reason: integration gate blocked by high-severity new violations
- Minimal fix scope:
  - fix missing dependency ID in `B.dependencies`
  - correct child granularity level to `parent + 1`
  - re-run gate and attach refreshed artifacts
- Retest condition:
  - `gate_decision` must become `pass` or policy-approved `warn`
  - updated artifacts must include result/sarif/metrics
