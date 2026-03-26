# Agent Orchestration SOP

## 目标

建立可重复的多代理协作流程，避免上下文污染与责任漂移。

## RACI（建议）

- Architect: Responsible for 拆分、契约、DoD
- Feature Unit: Responsible for 实现、测试、文档同步
- Integrator: Responsible for 集成验收、回流、收口
- Tech Lead/Product: Accountable for 范围与优先级最终确认

## 编排流程

1. Architect 锁定边界和契约基线。
2. 按模块把任务分发给 Feature Unit（并行）。
3. Feature Unit 完成闭环并提交结构化报告（含模块级 Topology Gate 证据）。
4. Integrator 做一致性校验与集成测试，并执行集成级 Topology Gate。
5. 失败项回流到对应 Feature Unit，直至满足终止条件。

## 终止条件

- Feature Unit:
  - 受影响测试通过
  - lint/typecheck 通过（若启用）
  - 契约和文档已同步
  - 模块级 Topology Gate 结果已附带（`gate_decision`/`policy_version`/`decision_reason`）
- Integrator:
  - 集成检查通过
  - 集成级 Topology Gate 非 `block`
  - 决策和状态文件已更新

## 升级路径（Escalation）

- 契约冲突：升级给 Architect 决策并记录在 `decisions_log.md`
- 时间风险：压缩范围，先保证 P1 feature 可上线
- 质量风险：禁止跳过门禁，必要时回滚到上一个稳定契约版本
- 门禁阻断：`gate_decision=block` 时不得跨模块热修，必须回流原 Feature Unit 处理
