# ETG v1.1 RC Decision

## 收口结论

- RC Decision: **不准入（NO-GO）**
- 决策时间: 2026-03-18 (UTC)
- 决策依据: 端到端演练产物显示 `gate_decision=block`

## 判定依据

来自 `reports/topology-gate-result.json`：

- `gate_decision`: `block`
- `policy_version`: `1.1.0`
- `decision_reason`: `new_max(0.900) >= warn_lt(0.800)`

根据 v1.1 规则：`block` 必须阻断合并并回流，不满足 RC 准入条件。

## 观察窗状态

- 当前策略仍允许观察窗机制（`warn` 场景），但本次为 `block`，观察窗不适用。
- 观察窗治理要求保持有效：
  - 记录 `window_start_at` / `window_end_at` / `window_owner`
  - 到期必须移除 `--warn-as-pass`

## 残余风险

1. 结构性问题未收敛（dangling + level inconsistency）会持续触发阻断。
2. 若回流修复范围不清晰，可能导致重复失败。
3. 观察窗到期动作若遗漏，会造成策略语义漂移。

## 放行前置条件（从 NO-GO 到 GO）

1. Feature Unit 完成最小修复并重新提交证据包。
2. 复跑后满足：
   - `gate_decision` 非 `block`
   - 证据字段完整（`gate_decision`/`policy_version`/`decision_reason`）
3. Integrator 复核通过并更新交接记录。
