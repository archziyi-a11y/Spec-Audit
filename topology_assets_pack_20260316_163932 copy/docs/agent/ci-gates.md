# Topology Gate CI Gates

## Blocking Gates

1. Dependency install succeeds.
2. Test suite passes:
   - `tests/test_basic.py`
   - `tests/test_integration.py`
   - `tests/test_e2e_flow.py`
   - `tests/test_fixture_matrix.py`
   - `tests/test_sarif_stability.py`
   - `tests/test_governance_rules.py`
3. Fixture matrix summary command runs and emits matrix report.
4. Topology audit command executes and emits JSON + SARIF + metrics artifacts.
5. Result contract is schema-valid unless explicitly skipped.
6. Policy change guard:
   - If `config/topology-gate-policy.yaml` changed, PR must also include `tests/**` and `docs/**` changes.

## Gate Inputs

- `plan_tree.json`
- `config/topology-gate-policy.yaml`
- `baseline/topology-baseline.json`
- `suppressions/topology-suppressions.yaml`
- `schemas/topology-gate-result.schema.json`

## Gate Outputs

- `reports/topology-gate-result.json`
- `reports/topology-gate.sarif`
- `reports/fixture-matrix-summary.json`
- `reports/metrics/topology-gate-metrics.json`
- CI artifact bundle: `reports/`

## Gate Decision Mapping

- `pass`: no new actionable violations
- `warn`: actionable findings remain; in 48h observation window CI can pass with warning log
- `block`: blocking findings exist, release must stop

## Observation Window Rule

- Current v1.0 rollout uses `--warn-as-pass` in CI during a 48h stabilization window.
- `block` is always hard-fail.
- After observation window closes, remove `--warn-as-pass` and enforce `warn` as non-zero exit.

## Observation Window Record (Mandatory)

- Window start time (`window_start_at`): when the commit enabling `--warn-as-pass` is merged to default branch.
- Window end time (`window_end_at`): `window_start_at + 48h`.
- Owner (`window_owner`): release owner or CI owner.
- Expiry action (must be explicit):
  1. remove `--warn-as-pass` from CI command;
  2. verify `warn` returns non-zero exit code;
  3. record completion in release checklist/integration report.
- If window is extended, create an exception record with approver, reason, and new expiry.

## CI Owner Checklist

- [ ] Workflow triggers include `src/topology_gate/**`, `tests/**`, `schemas/**`, `config/**`.
- [ ] Artifact upload is enabled for `reports/`.
- [ ] `block` decision fails pipeline immediately.
- [ ] `warn` decision emits observation-window warning log.
- [ ] Decision evidence (`policy_version` + `decision_reason`) is present in logs.
