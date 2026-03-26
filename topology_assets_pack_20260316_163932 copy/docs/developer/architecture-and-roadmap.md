# Topology Gate Architecture and Roadmap

## System Positioning

Topology Gate is a standalone audit module for dependency topology validation.
It is intentionally decoupled from legacy orchestration runtime surfaces.

## Runtime Boundary

- Core runtime:
  - `src/topology_gate/**`
  - `src/utils/galois_checker.py`
- Governance assets:
  - `schemas/topology-gate-result.schema.json`
  - `config/topology-gate-policy.yaml`
  - `baseline/topology-baseline.json`
  - `suppressions/topology-suppressions.yaml`

See boundary contract in `contracts/topology-gate-boundary.md`.

## Data Flow

1. Input plan tree (`plan_tree.json`)
2. Topology analysis (`GaloisChecker`)
3. Governance classification (`new`, `known`, `suppressed`)
4. Decision derivation (`pass`, `warn`, `block`)
5. Contracted JSON output + SARIF output
6. CI artifact publication

## Roadmap Alignment

- v0.2a: decoupling and minimal runtime hardening (`TG-200`)
- v0.2b:
  - result contract + schema (`TG-201`)
  - noise governance (`TG-202`)
  - SARIF bridge (`TG-203`)
  - integration closeout (`TG-204`)
- v1.0:
  - hard gate CI enforcement with 48h warn observation window
  - policy traceability (`policy_version`, `decision_reason`)
  - suppression anti-abuse (`owner/reason/ticket/expires_at`)
  - fixture matrix regression (`fixtures/plan_trees`)
  - SARIF consumption closure + evidence template
  - metrics snapshot archive (`reports/metrics/topology-gate-metrics.json`)
  - release exception governance and preflight closeout

## Primary Planning Reference

- `h:\\郭子仪\\Documents\\data\\plans\\topology-gate-v0.2-industrial-plan.md`
