# Integration Checklist

## Contract Consistency
- [ ] All changed APIs synced in `contract_docs/`
- [ ] No incompatible schema drift
- [ ] Error codes/messages aligned

## Quality Gates
- [ ] Changed-scope unit tests pass
- [ ] lint pass (if enabled)
- [ ] typecheck pass (if enabled)
- [ ] Integration tests pass
- [ ] Topology Gate executed before merge
- [ ] `gate_decision` is not `block`
- [ ] `policy_version` recorded in integration evidence
- [ ] `decision_reason` recorded and auditable

## Handoff
- [ ] `decisions_log.md` updated
- [ ] `features.json` status updated
- [ ] Release notes drafted
- [ ] Rollback points documented
- [ ] `reports/topology-gate-result.json` attached
- [ ] `reports/topology-gate.sarif` attached
- [ ] `reports/metrics/topology-gate-metrics.json` attached
