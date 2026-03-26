---
name: Enterprise-Topology Gate v1.1 Coupling
overview: 将 enterprise-ai-workflow-template 与 Topology Gate 从半自动协作升级为模板内置强门禁流程，完成触发点固化、字段对齐、Skill 联动与端到端证据闭环。
todos:
  - id: etg-p0-t1
    content: 在 README/SOP 固化 Topology Gate 触发点与责任分工（Feature Unit 提交前、Integrator 合并前）
    status: pending
  - id: etg-p0-t2
    content: 扩展模板资产字段（integration_checklist/features/test_report）对齐 gate_decision/policy_version/decision_reason
    status: pending
  - id: etg-p0-t3
    content: 更新 architect/feature-unit/integrator prompts，固化 gate 触发与失败回流动作
    status: pending
  - id: etg-p1-t4
    content: 更新 enterprise-ai-workflow Skill（SKILL/reference/examples）加入阶段性调用 Topology Gate 规则
    status: pending
  - id: etg-p1-t5
    content: 完成一次端到端演练并产出证据包（json/sarif/metrics/integration report）
    status: pending
  - id: etg-r-t6
    content: 发布治理收口与 v1.1 RC 判定（观察窗到期动作、残余风险、放行结论）
    status: pending
isProject: true
---

# Enterprise Workflow × Topology Gate v1.1 Todo 执行版

## 依赖关系（必须遵守）

- `etg-p0-t1` -> `etg-p0-t2` -> `etg-p0-t3`
- `etg-p0-t3` 完成后，才放行 `etg-p1-t4`
- `etg-p1-t4` 完成后，才放行 `etg-p1-t5`
- `etg-p1-t5` 完成后，才放行 `etg-r-t6`

## 阶段 DoD

## P0 DoD（T1/T2/T3）

- 模板文档明确：何时跑 gate、谁负责、失败怎么回流、产物放哪
- 模板资产可追溯：`gate_decision`、`policy_version`、`decision_reason`
- prompts 中出现可执行 gate 触发规则，且 Integrator 对 `block` 有阻断语义

## P1 DoD（T4/T5）

- Skill 可引导 Agent 在正确阶段调用 Topology Gate
- 至少 1 次完整链路证据包可复现：
  - `reports/topology-gate-result.json`
  - `reports/topology-gate.sarif`
  - `reports/metrics/topology-gate-metrics.json`
  - integration report（含通过/回流结论）

## 收口 DoD（T6）

- 观察窗起止与到期动作已写入发布治理文档
- 形成 v1.1 RC 判定（准入/不准入）与后续改进项

## 建议排期（6 天）

- D1-D2：`etg-p0-t1` + `etg-p0-t2` + `etg-p0-t3`
- D3-D4：`etg-p1-t4`
- D5：`etg-p1-t5`
- D6：`etg-r-t6`

## 执行规则

- 任一 P0 任务未达 DoD，不得进入 P1。
- 未形成端到端证据包，不得出 RC 结论。
- 若观察窗到期仍保留 `--warn-as-pass`，必须挂接例外审批记录。
