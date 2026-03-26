# Debt Burndown Log

## Objective

Track and reduce technical debt inherited from the Prometheus split.

## Baseline Debt Inventory

### DB-001 Legacy dependency bloat
- Status: closed
- Description: `requirements.txt` still includes LLM and frontend dependencies unrelated to topology gate runtime.
- Owner: TG-200
- Exit criteria: runtime dependencies narrowed to topology gate essentials.
- Resolution: Reduced dependency set to topology gate runtime and governance essentials.

### DB-002 Legacy CLI module coupling
- Status: closed
- Description: `src/cli/**` contains imports to unavailable modules (`src.agents`, `src.core.mcp_bus`).
- Owner: TG-200
- Exit criteria: topology gate runtime does not import legacy CLI paths.
- Resolution: Added boundary contract and automated test that blocks legacy imports in `src/topology_gate/**`.

### DB-003 Missing governance assets
- Status: closed
- Description: baseline, suppressions, schema and SARIF artifacts are not yet standardized.
- Owner: TG-201/TG-202/TG-203
- Exit criteria: governance assets and tests are in place.
- Resolution: Added result schema, policy, baseline/suppressions templates, SARIF output and CI artifact upload.

## Change Log

- 2026-03-18: Initialized debt inventory for standalone topology gate.
- 2026-03-18: Closed DB-001/002/003 after v0.2 implementation and regression pass.
