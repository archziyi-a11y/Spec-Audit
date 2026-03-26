# Topology Gate Integration Report v1.0

## Scope

本次集成覆盖 v1.0 冲刺目标：

1. CI 硬门禁（`block` 强失败，`warn` 48h 观察窗）
2. 策略追溯字段（`policy_version`、`decision_reason`）
3. 治理防滥用（suppression 强制字段 + baseline 历史）
4. 样本矩阵回归与汇总
5. SARIF 稳定性回归与消费说明
6. 指标快照归档
7. 双轨文档与发布例外流程

## Validation Evidence

- Tests:
  - `tests/test_basic.py`
  - `tests/test_integration.py`
  - `tests/test_e2e_flow.py`
  - `tests/test_fixture_matrix.py`
  - `tests/test_sarif_stability.py`
  - `tests/test_governance_rules.py`
- CI workflow:
  - `.github/workflows/topology-ci.yml`
- CI script:
  - `ci/run_topology_ci.ps1`
- Artifacts:
  - `reports/topology-gate-result.json`
  - `reports/topology-gate.sarif`
  - `reports/fixture-matrix-summary.json`
  - `reports/metrics/topology-gate-metrics.json`

## Gate Outcome

- `block`: 必须阻断流水线
- `warn`: 观察窗期间允许放行但必须带告警日志
- `pass`: 正常放行

## Residual Risks

- `warn` 观察窗结束后需要切换为严格非零退出码。
- `false_positive_return_rate` 当前为治理代理指标，后续可接入人工反馈数据源提升准确性。

## RC Decision

v1.0 RC 准入条件：所有 P0 目标达成，且 CI 与文档流程可由新成员独立执行。
