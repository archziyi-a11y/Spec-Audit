# Enterprise Workflow × Topology Gate v1.1 耦合落地计划

## 1. 计划目标

将当前“可跑通的半自动流程”升级为“模板内置强门禁流程”，使 Agent 在正确阶段自动、可追溯地调用 Topology Gate，并形成可审计证据链。

目标状态：

- 触发时机明确：Feature Unit 提交前 + Integrator 合并前
- 门禁语义明确：`block` 必阻断，`warn` 受观察窗约束
- 证据格式统一：`gate_decision`、`policy_version`、`decision_reason`
- 模板即规范：新成员仅依靠模板文档即可完成流程执行

---

## 2. 范围（In Scope）

- `enterprise-ai-workflow-template`：
  - `README.md`
  - `sop/agent-orchestration.md`
  - `sop/distribution-and-handoff.md`
  - `prompts/architect.prompt.md`
  - `prompts/feature-unit.prompt.md`
  - `prompts/integrator.prompt.md`
  - `templates/integration_checklist.md`
  - `templates/features.json`
  - `templates/test_report.json`
- `.cursor/skills/enterprise-ai-workflow/`：
  - `SKILL.md`
  - `reference.md`
  - `examples.md`
- 联合验收证据：
  - `reports/topology-gate-result.json`
  - `reports/topology-gate.sarif`
  - `reports/metrics/topology-gate-metrics.json`

Out of scope：

- 重写 Topology Gate 核心算法
- 引入新的外部平台插件（仅提供接入说明与验证路径）

---

## 3. 分阶段任务

## Phase P0（2-3 天）：把 Topology Gate 固化为模板强制节点

### T1. 主流程嵌入门禁触发点

改造内容：

- 在模板 `README` 与 SOP 中增加强制触发点：
  - Feature Unit 交付前：执行模块级 gate（允许观察窗策略）
  - Integrator 合并前：执行集成级 gate（`block` 必阻断）
- 统一命令与产物路径约定（json/sarif/metrics）

DoD：

- 文档明确“何时跑、谁跑、失败怎么处理、产物在哪”
- 不再依赖口头约定触发 gate

### T2. 模板资产字段固化

改造内容：

- `templates/integration_checklist.md` 增加：
  - `gate_decision`
  - `policy_version`
  - `decision_reason`
- `templates/features.json` 增加门禁状态字段：
  - `topology_gate_status`（建议值：`pending/pass/warn/block`）
  - `topology_gate_artifacts`（可选，记录结果路径）
- `templates/test_report.json` 增加 topology gate 结果区

DoD：

- 任一任务/交付报告可追溯到门禁判定与策略版本
- Integrator 能据此做准入决策

### T3. Prompt 触发逻辑固化

改造内容：

- `architect.prompt.md`：在规划阶段定义 gate 执行范围（module/integration）
- `feature-unit.prompt.md`：要求提交前附带 gate 证据
- `integrator.prompt.md`：`block` 不可合并，失败项回流原责任单元

DoD：

- Prompt 中出现可执行的 gate 触发指令
- 回流动作与责任边界清晰

---

## Phase P1（2 天）：Skill 与端到端闭环

### T4. Skill 规则联动

改造内容：

- 更新 `.cursor/skills/enterprise-ai-workflow`：
  - 在 `SKILL.md` 增加阶段性 gate 调用规则
  - 在 `reference.md` 增加门禁字段要求与回流规则
  - 在 `examples.md` 增加“门禁未通过回流”的示例会话
- 增加观察窗记录要求：
  - `window_start_at`
  - `window_end_at`
  - `window_owner`

DoD：

- Skill 能显式指导 Agent 在合适阶段调用 Topology Gate
- 观察窗管理可追踪

### T5. 端到端演练（真实跑通证明）

改造内容：

- 选择一个最小跨模块示例 feature
- 按 Architect -> Feature Unit -> Integrator 路径完成一次全流程
- 输出证据包：
  - `topology-gate-result.json`
  - `topology-gate.sarif`
  - `topology-gate-metrics.json`
  - integration report（含通过或回流结论）

DoD：

- 至少 1 次可复现实操链路
- 任意 reviewer 可基于证据独立判断是否准入

---

## Phase R（1 天）：发布治理收口

### T6. 收口与 RC 判定

改造内容：

- 将观察窗策略和到期动作写入发布核对项
- 输出 v1.1 RC 判定结论：
  - 是否已从“半自动”升级为“模板内置强门禁”
- 补充 residual risks 与下一迭代建议

DoD：

- 新成员可按文档独立跑通
- 发布评审不依赖口头补充关键规则

---

## 4. 建议排期（6 天）

- D1-D2：T1 + T2 + T3（P0）
- D3-D4：T4（P1）
- D5：T5（端到端演练）
- D6：T6（发布收口 + RC 判定）

---

## 5. 里程碑与放行规则

- M1（P0 完成）：模板层已内置 gate 触发与字段约束
- M2（P1 完成）：Skill 层具备门禁联动与回流指导
- M3（R 完成）：有端到端证据包，可做 v1.1 RC 评审

放行规则：

- 任一 P0 未达 DoD，禁止进入 P1
- 无端到端证据，不得出 RC 结论

---

## 6. 风险与应对

- 风险：模板约束增强影响初期交付速度
  - 应对：Feature Unit 阶段允许 `warn` 观察窗，但 Integrator 阶段维持 `block` 强阻断
- 风险：Agent 调用时机不稳定
  - 应对：将触发时机写入 Prompt + SOP + Checklist 三重约束
- 风险：证据过多但不可审计
  - 应对：统一产物路径和字段名，所有报告引用同一组门禁字段
- 风险：观察窗长期不收敛
  - 应对：强制记录起止时间；到期未切换必须走例外审批

---

## 7. 验收清单（最终）

- [ ] 模板文档已明确 Topology Gate 触发点与责任人
- [ ] Prompt 已固化门禁触发与失败回流动作
- [ ] 模板资产已包含 `gate_decision/policy_version/decision_reason`
- [ ] Skill 已包含阶段调用规则与观察窗记录规则
- [ ] 至少 1 次端到端流程有证据包
- [ ] 形成 v1.1 RC 结论与后续迭代项
