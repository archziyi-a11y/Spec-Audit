# Decisions Log

## D-TG-001
- Context: Split topology auditing into a standalone module.
- Options:
  - Keep coupling with Prometheus orchestration runtime
  - Introduce strict module boundary and freeze legacy surfaces
- Choice: Introduce strict module boundary and freeze legacy surfaces.
- Rationale: Industrial gate integration requires stable, minimal runtime surface.
- Impact: Added boundary contract and debt burndown ledger.

## D-TG-002
- Context: Gate decision representation for CI and downstream tooling.
- Options:
  - Keep severity-only output
  - Add normalized decision state (`pass`, `warn`, `block`)
- Choice: Add normalized decision state.
- Rationale: Pipelines and review bots require deterministic gate state.
- Impact: Result contract and schema workstream required (`TG-201`).

## D-TG-003
- Context: Historical debt noise creates false-positive blocks in industrial rollout.
- Options:
  - Keep severity-only decisioning
  - Add baseline and suppressions governance layer
- Choice: Add baseline and suppressions governance layer.
- Rationale: Preserve strict gate for new risks while allowing legacy debt migration.
- Impact: Introduced violation fingerprinting and governance summary (`TG-202`).

## D-TG-004
- Context: Enterprise audit platforms require standard ingestion format.
- Options:
  - Keep proprietary JSON only
  - Add SARIF bridge output
- Choice: Add SARIF bridge output.
- Rationale: SARIF enables direct CI artifact and PR annotation integration.
- Impact: Added SARIF emitter and CI artifact upload path (`TG-203`).

## D-TG-005
- Context: Plan required strict decoupling checks before feature expansion.
- Options:
  - Validate manually
  - Encode decoupling checks as test and boundary contract
- Choice: Encode checks as test and boundary contract.
- Rationale: Prevent regression into legacy import chain.
- Impact: Added boundary contract and automated anti-coupling test (`TG-200`).
