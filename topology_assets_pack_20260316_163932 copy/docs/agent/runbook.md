# Topology Gate Agent Runbook

## Scope

Operational runbook for Topology Gate v1.0 strong-gate execution.

## Execution Order

1. Hard gate + policy traceability + governance anti-abuse
2. Fixture matrix regression
3. SARIF consumption validation
4. Metrics snapshot archive
5. Release governance closeout

Do not skip order. `TG-200` must pass before `TG-201+`.

## Required Commands

```powershell
python -m pip install -r requirements.txt
python -m pytest tests/test_basic.py tests/test_integration.py tests/test_e2e_flow.py tests/test_fixture_matrix.py tests/test_sarif_stability.py tests/test_governance_rules.py -q
python -m scripts.run_fixture_matrix --fixtures-dir fixtures/plan_trees --output reports/fixture-matrix-summary.json
python -m src.topology_gate plan_tree.json --format json --output reports/topology-gate-result.json --sarif-output reports/topology-gate.sarif --metrics-output reports/metrics/topology-gate-metrics.json --warn-as-pass
```

## Gate Policy

- `pass`: exit code `0`
- `warn`: observation window can return `0` with `--warn-as-pass`
- `block`: exit code `2`

See `config/topology-gate-policy.yaml`.

## Failure Handling

When any gate fails:

1. Stop release progression.
2. Record failure in integration report.
3. Apply minimal-scope fix.
4. Re-run full test and audit commands.

## Required Artifacts

- `reports/topology-gate-result.json`
- `reports/topology-gate.sarif`
- `reports/fixture-matrix-summary.json`
- `reports/metrics/topology-gate-metrics.json`
- Evidence for policy version + decision reason in CI logs
