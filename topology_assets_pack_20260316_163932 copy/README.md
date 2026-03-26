# Topology Gate

这个目录是独立化后的 Topology Gate 模块，用于工业审计系统中的拓扑门禁能力。

## 目录内容

- `src/utils/galois_checker.py`  
  核心拓扑审计器（DAG 校验、环检测、孤立节点、不可达节点、悬空依赖、层级一致性）。
- `src/topology_gate/cli.py` / `src/topology_gate/__main__.py`  
  独立 Topology Gate CLI（`python -m src.topology_gate ...`）。
- `src/topology_gate/engine.py`  
  结果契约、baseline/suppressions 判定、SARIF 输出桥接。
- `schemas/topology-gate-result.schema.json`  
  machine-readable 结果结构契约。
- `config/topology-gate-policy.yaml`  
  决策阈值与退出码策略。
- `baseline/topology-baseline.json`  
  历史问题基线。
- `suppressions/topology-suppressions.yaml`  
  抑制规则（强制 owner/reason/ticket/expires_at）。
- `fixtures/plan_trees/*.json`  
  真实样本矩阵（clean/cycle/dangling/level_jump/mixed/legacy_debt）。
- `requirements.txt`  
  独立模块最小依赖声明。
- `tests/test_basic.py` / `tests/test_integration.py` / `tests/test_e2e_flow.py` / `tests/test_fixture_matrix.py` / `tests/test_sarif_stability.py` / `tests/test_governance_rules.py`  
  独立 Topology Gate 回归用例（含 schema、baseline/suppressions、SARIF）。
- `ci/run_topology_ci.ps1`  
  Windows 下可直接执行的 CI 集成脚本（安装依赖、跑测试、输出 json/sarif）。
- `.github/workflows/topology-ci.yml`  
  GitHub Actions CI 工作流（Linux runner，自动安装依赖、执行拓扑审计并上传 artifacts）。

## 最小运行方式

在该目录执行：

```powershell
python -m pip install -r requirements.txt
python -m scripts.run_fixture_matrix --fixtures-dir fixtures/plan_trees --output reports/fixture-matrix-summary.json
python -m src.topology_gate plan_tree.json --format json --output reports/topology-gate-result.json --sarif-output reports/topology-gate.sarif --metrics-output reports/metrics/topology-gate-metrics.json --warn-as-pass
```

> 说明：默认读取当前目录下的 `plan_tree.json`，也可以传入自定义路径。

## CI 集成（Windows）

```powershell
pwsh -File "ci/run_topology_ci.ps1" -PlanTreePath "plan_tree.json"
```

> 本包已同时提供 PowerShell CI 脚本与 GitHub Actions workflow，可按你的仓库平台直接启用。

## 在主流程中的接入点

如果你要把 Topology Gate 嵌入新项目，建议优先复用：

1. `GaloisChecker.audit()`：获取结构化梯度结果；
2. CLI `python -m src.topology_gate <plan_tree.json>` 作为门禁命令；
3. 结果契约（`gate_decision`、`policy_version`、`decision_reason`、`violations.status`、`governance`）接入你的发布策略。
4. `reports/topology-gate.sarif` 直接接企业平台/PR 注释。

## 迁移注意事项

- 若仅迁移拓扑检查，可只保留：
  - `src/utils/galois_checker.py`
  - `src/topology_gate/**`
  - `schemas/topology-gate-result.schema.json`
  - `config/topology-gate-policy.yaml`
  - `baseline/topology-baseline.json`
  - `suppressions/topology-suppressions.yaml`
- 本模块默认不依赖旧 Prometheus agents/mcp 运行链路。
