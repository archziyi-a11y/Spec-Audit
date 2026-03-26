# Distribution and Handoff SOP

## 目标

让“任务分发 -> 执行 -> 验收 -> 交接”全过程可追踪、可审计、可复用。

## 分发策略

1. 按 `context_map.json` 的模块边界分发，不按人力随意切分。
2. 每个分发单元必须附带：
   - feature 描述与 DoD
   - 关联契约片段
   - owned paths 范围
   - 验收标准
3. 不完整上下文不得下发执行。

## 交付包标准（Feature Unit -> Integrator）

- 变更摘要（做了什么、为什么）
- 契约变更清单
- 测试结果（含失败说明）
- 风险与回滚建议
- Topology Gate 证据：
  - `gate_decision`
  - `policy_version`
  - `decision_reason`
  - `reports/topology-gate-result.json`
  - `reports/topology-gate.sarif`
  - `reports/metrics/topology-gate-metrics.json`

## 验收与回流

- Integrator 不负责“替开发补逻辑”
- 不通过即回流原 Feature Unit
- 若 `gate_decision=block`，必须直接回流，不得合并
- 回流必须写明：
  - 失败原因
  - 最小修复范围
  - 复测条件

## 最终交接（Integrator -> Team）

- 更新 `decisions_log.md`
- 更新 `features.json` 状态（done/blocked）
- 生成简版发布说明（变更、风险、验证点）
