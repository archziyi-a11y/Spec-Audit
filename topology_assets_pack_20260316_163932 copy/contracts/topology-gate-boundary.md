# Topology Gate Boundary Contract

## Scope

This document defines the execution boundary for the standalone Topology Gate module.

## Core Runtime Surface

- `src/topology_gate/**`
- `src/utils/galois_checker.py`

Only these paths are allowed to define gate runtime behavior.

## Adapter Surface

- `ci/**`
- `.github/workflows/topology-ci.yml`
- `README.md`
- `pyproject.toml`
- `requirements.txt`

These files may integrate the gate into CI and packaging but must not embed legacy orchestration logic.

## Frozen Legacy Surface

The following paths are considered legacy and are frozen for standalone runtime:

- `src/cli/**`
- `src/core/**`
- `prometheus.py`
- `verify_config.py`
- `config/default.yaml` (except optional policy references)

These paths must not be imported by `src/topology_gate/**`.

## Import Policy

- Allowed: `src.topology_gate -> src.utils.galois_checker`
- Disallowed: `src.topology_gate -> src.cli|src.core|src.agents`

## Release Gate Conditions

For `TG-200` completion:

1. Topology gate CLI runs without importing frozen legacy surface.
2. Tests and CI pass without requiring legacy runtime modules.
3. Dependency set is minimized and documented.
4. Any unavoidable legacy references are listed in `docs/debt-burndown.md`.
