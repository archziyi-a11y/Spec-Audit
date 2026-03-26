# Release Governance v1.1 (Enterprise Workflow + Topology Gate)

## 目标

定义 ETG v1.1 的发布收口规则，确保门禁策略、观察窗和例外流程可审计、可追踪。

## 发布前必核项

1. 交付报告中必须包含：
   - `gate_decision`
   - `policy_version`
   - `decision_reason`
2. 门禁产物路径必须存在：
   - `reports/topology-gate-result.json`
   - `reports/topology-gate.sarif`
   - `reports/metrics/topology-gate-metrics.json`
3. 若 `gate_decision=block`，直接拒绝合并并回流原 Feature Unit。

## 观察窗治理（48h）

- `window_start_at`：启用 `--warn-as-pass` 的提交合入默认分支时刻（UTC）。
- `window_end_at`：`window_start_at + 48h`（UTC）。
- `window_owner`：发布负责人或 CI 负责人。

到期动作（必须完成）：

1. 从 CI 命令移除 `--warn-as-pass`。
2. 验证一次 `warn` 返回非零退出码。
3. 在发布记录里写入“观察窗关闭完成时间”。

## 例外流程

- 到期后仍需保留 `--warn-as-pass` 时，必须提交例外记录：
  - 审批人
  - 原因
  - 新到期时间
  - 补测义务与复盘时限

## RC 判定规则

- 准入：
  - 所有 P0 规则已落地
  - 至少 1 次端到端证据链可复现
  - 无未批准例外
- 不准入：
  - 缺失门禁证据字段
  - `block` 未触发阻断
  - 观察窗到期动作缺失或不可验证
