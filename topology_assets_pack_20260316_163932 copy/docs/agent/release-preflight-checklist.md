# Topology Gate Release Preflight Checklist

## 1) Scope & Status

- [ ] Release scope is Topology Gate only.
- [ ] `features.json` shows `TG-200` to `TG-204` as `done`.
- [ ] `decisions_log.md` and integration report are updated.

## 2) Environment

- [ ] Install dependencies:

```powershell
python -m pip install -r requirements.txt
```

- [ ] CLI smoke:

```powershell
python -m src.topology_gate --help
```

## 3) Blocking Commands

- [ ] Run tests:

```powershell
python -m pytest tests/test_basic.py tests/test_integration.py tests/test_e2e_flow.py tests/test_fixture_matrix.py tests/test_sarif_stability.py tests/test_governance_rules.py -q
python -m scripts.run_fixture_matrix --fixtures-dir fixtures/plan_trees --output reports/fixture-matrix-summary.json
```

- [ ] Run audit and emit artifacts:

```powershell
python -m src.topology_gate plan_tree.json --format json --output reports/topology-gate-result.json --sarif-output reports/topology-gate.sarif --metrics-output reports/metrics/topology-gate-metrics.json --warn-as-pass
```

## 4) Artifact Verification

- [ ] `reports/topology-gate-result.json` exists.
- [ ] `reports/topology-gate.sarif` exists.
- [ ] `reports/fixture-matrix-summary.json` exists.
- [ ] `reports/metrics/topology-gate-metrics.json` exists.
- [ ] JSON includes: `gate_decision`, `policy_version`, `decision_reason`, `severity`, `policy`, `violations`, `governance`, `artifacts`.

## 5) Governance Verification

- [ ] `baseline/topology-baseline.json` is readable.
- [ ] `suppressions/topology-suppressions.yaml` is readable.
- [ ] suppression 必须有 `owner/reason/expires_at/ticket`。
- [ ] Baseline updates occur only when explicitly requested.
- [ ] Baseline history contains update records (`updated_by/reason/fingerprint_count`)。

## 6) CI & Platform

- [ ] `.github/workflows/topology-ci.yml` runs successfully.
- [ ] `reports/` artifacts are uploaded.
- [ ] SARIF is consumable by target platform.

## 6.1) Observation Window Tracking (48h)

- [ ] `window_start_at` is recorded (UTC).
- [ ] `window_end_at = window_start_at + 48h` is recorded (UTC).
- [ ] `window_owner` is assigned.
- [ ] If now >= `window_end_at`, `--warn-as-pass` has been removed from CI.
- [ ] After removal, one validation run confirms `warn` returns non-zero exit.
- [ ] If not removed at expiry, an approved exception ticket is linked.

## 7) Rollback

- [ ] Fallback to minimum CLI behavior is documented.
- [ ] CI SARIF upload can be disabled without disabling test gates.

## 8) Decision

- [ ] All blocking checks passed -> release allowed.
- [ ] Any blocking check failed -> release denied and rollback/repair required.

## 9) Emergency Exception Flow

- [ ] Exception approver assigned (at least 1 of: release owner, architecture owner, quality owner).
- [ ] Exception ticket created with scope + risk + expiry (max 72h).
- [ ] Compensating controls recorded (manual verification steps).
- [ ] Follow-up obligations committed:补测、回滚演练、复盘截止时间。
- [ ] Exception closure evidence linked in release record.
