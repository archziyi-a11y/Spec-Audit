# Topology Gate v0.2b Integration Report

## Scope

This report covers integrated acceptance for:

- TG-200 (decoupling lane)
- TG-201 (result contract and schema)
- TG-202 (baseline/suppressions governance)
- TG-203 (SARIF bridge and CI artifacts)
- TG-204 (closeout and RC decision)

## Validation Evidence

- Full test suite:
  - `tests/test_basic.py`
  - `tests/test_integration.py`
  - `tests/test_e2e_flow.py`
- Result: `15 passed`
- CLI smoke:
  - `python -m src.topology_gate --help`
  - `python -m src.topology_gate <plan_tree> --format json --output reports/topology-gate-result.json --sarif-output reports/topology-gate.sarif`

## Gate Outcome

- Decoupling gate: pass
- Result contract gate: pass
- Noise governance gate: pass
- SARIF bridge gate: pass
- Overall release gate: pass

## Risk Notes

- Legacy code remains in repository as frozen surface; boundary policy prevents runtime coupling.
- Baseline governance can hide real issues if misused; review process remains mandatory.

## Rollback Points

- Revert to previous CLI-only behavior by disabling governance/sarif options.
- Restore prior dependency file if external tooling depends on removed packages.

## RC Decision

`v0.2b` is accepted as release candidate under current topology-gate scope.
