# Integration Report — F-WEB-001（归档）

> 由 Integrator 出具，与 `workspace/features.json` 中 **`F-WEB-001`** 的 `topology_gate_evidence` 一致；修订时请同步 JSON。

## Integration Report（核对并执行 Integrator 提示词：针对 `F-WEB-001`）

- **Overall result**：**pass（模块级收口）**
- **Gate decision summary**：
  - `gate_decision`：`pass`
  - `policy_version`：`D-POV-004+D-POV-006-module-tier+D-POV-008-placeholder`
  - `decision_reason`（证据要点）：仓库未检出可直接执行的 Topology 引擎入口，因此按 `D-POV-008` 采用**占位 pass**；门禁依据为
    - `python -m pytest tests/web tests/etl tests/reasoning`（先前汇总显示 39 passed）
    - `python -m ruff check src tests`（All checks passed）
    - `python -m mypy src/specaudit`（no issues）
    - 并复用了既有 `reports/topology-gate-result.json` / `reports/topology-gate.sarif` / `reports/metrics/topology-gate-metrics.json`
- **Conflict list**：无
- **Merge order（建议）**：
  - `F-ETL-* / F-RSN-*` 均已 `module gate pass`，因此 `F-WEB-001` 可以作为下游模块纳入（但要进入「集成级收口/发布」，仍需等 `F-SKL-001/002` 完成，因为当前 `F-SKL-*` 为 `todo` 且集成级 gate 证据未落地）。
- **Regression checklist（本轮已覆盖）**：
  - `python -m pytest tests/web -q`：**2 passed**
  - `python -m ruff check src tests`：All checks passed
  - `python -m mypy src/specaudit`：Success

**补充**：`tests/web/fixtures/sample-material-qualification.zip` 在本地已存在（目录可见），因此「固定 zip 测试路径」条件成立。
