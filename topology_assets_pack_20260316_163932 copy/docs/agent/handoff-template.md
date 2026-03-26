# Feature Unit -> Integrator Handoff Template

Use this template when a Feature Unit submits work for integration review.

---

## 1) Handoff Metadata

- Feature ID:
- Module ID:
- Owner (Feature Unit):
- Handoff Time (UTC):
- Related Branch/Commit:

---

## 2) Scope Summary

- What was implemented:
- Why this change is needed:
- Out of scope (explicitly not changed):

---

## 3) Changed Assets

- Code paths:
  - `...`
- Config paths:
  - `...`
- Contract/schema paths:
  - `...`
- Docs updated:
  - `...`

---

## 4) Gate-Relevant Output

- Gate decision expectation (`pass/warn/block`):
- Expected severity range:
- Violations expected (if any):
  - Type:
  - Reason:
  - Status (`new/known/suppressed`):

---

## 5) Test Evidence

- Unit test command:
- Unit test result:
- Integration test command:
- Integration test result:
- CLI smoke command:
- CLI smoke result:

---

## 6) Artifacts

- JSON result path: `reports/topology-gate-result.json`
- SARIF path: `reports/topology-gate.sarif`
- Additional artifacts:
  - `...`

---

## 7) Governance Notes

- Baseline updated? (`yes/no`):
- If yes, why:
- Suppressions added? (`yes/no`):
- If yes, list fingerprint / owner / expiry / reason:

---

## 8) Risk & Rollback

- Known risks:
  - `...`
- Rollback steps (minimal scope):
  1. ...
  2. ...
- Safe restore point:

---

## 9) Integrator Checklist

- [ ] Scope matches feature definition
- [ ] DoD claims have evidence
- [ ] Artifacts are present and readable
- [ ] Gate behavior matches expected decision
- [ ] No unauthorized cross-boundary change
- [ ] Rollback path is executable

---

## 10) Integrator Decision

- Decision: `accept / return_for_fix`
- Reason:
- Minimal fix scope (if returned):
- Retest conditions:
