# Integration Checklist — SpecAudit POV

## 阶段二：任务初始化（Alignment）— Integrator

完成于 **CONTRACT_BASELINE_POV_2026-03-25**（见 `decisions_log.md` **D-POV-007**）。

- [x] 根目录 `pyproject.toml` 与 `src/specaudit/{etl,reasoning,openclaw_skill}` 已创建，与 `context_map.json` 一致
- [x] `python -m pip install -e ".[dev]"` 可安装
- [x] `pytest tests` 通过（占位用例）
- [x] `ruff check src tests` 通过
- [x] `mypy src/specaudit` 通过（当前严格度见 `pyproject.toml`）
- [x] `workspace/contract_docs/` 基线已枚举冻结（D-POV-007）
- [x] `distribution_sheet.md` 与 `features.json`（含 F-ETL-002 / F-RSN-002 / F-SKL-002）对齐

## Contract Consistency

- [ ] All changed APIs / schemas synced in `contract_docs/`
- [ ] No incompatible schema drift between ETL output and Reasoning input
- [ ] Error codes/messages aligned across modules and `openclaw_skill_surface.yaml`

## Quality Gates

- [ ] Changed-scope unit tests pass
- [ ] ruff pass (if enabled)
- [ ] mypy pass (if enabled)
- [ ] Integration tests pass (`audit_agent_qualifications` 主路径)
- [ ] Topology Gate executed before merge
- [ ] `gate_decision` is not `block`
- [ ] `policy_version` recorded in integration evidence
- [ ] `decision_reason` recorded and auditable

## Handoff

- [ ] `decisions_log.md` updated
- [ ] `features.json` status updated
- [ ] Release notes drafted (POV scope)
- [ ] Rollback points documented
- [ ] 仓库根 `reports/topology-gate-result.json` 已生成或更新（POV 占位须符合 **D-POV-008**）
- [ ] 仓库根 `reports/topology-gate.sarif` attached
- [ ] 仓库根 `reports/metrics/topology-gate-metrics.json` attached
