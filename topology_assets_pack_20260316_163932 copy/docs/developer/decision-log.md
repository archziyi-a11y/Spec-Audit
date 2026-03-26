# Decision Log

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

## D-TG-006
- Context: v1.0 requires policy-level traceability in every gate artifact.
- Options:
  - Keep policy details nested only under `policy.version`
  - Promote trace fields (`policy_version`, `decision_reason`) to top-level
- Choice: Promote trace fields to top-level and CI logs.
- Rationale: Incident triage and release review require direct evidence without deep parsing.
- Impact: Updated result contract/schema and CI decision enforcement logs.

## D-TG-007
- Context: warn decisions should not permanently weaken production gates.
- Options:
  - Always treat `warn` as hard-fail
  - Introduce time-bounded observation window
- Choice: Use a 48h observation window via `--warn-as-pass`, keep `block` hard-fail.
- Rationale: Stabilize rollout while preserving strict blocking for high-severity risk.
- Impact: CI updated with explicit warn-window logging and block interruption.

## D-TG-008
- Context: suppression entries were vulnerable to governance abuse.
- Options:
  - Keep loose suppression format
  - Require owner/reason/ticket/expires_at and reject invalid entries
- Choice: Enforce required suppression metadata and warning-based rejection.
- Rationale: Exceptions must be attributable, time-bounded, and auditable.
- Impact: Added suppression validation warnings and governance regression tests.
