# Enterprise AI Workflow Template Pack

这个模板包用于把你的 `上下文闭环` 方法论标准化为可执行工程资产，目标是：

- 统一规划、开发、集成、交接流程
- 降低多代理协作中的信息损耗
- 让新成员可以按模板快速启动项目

## 目录结构

```
enterprise-ai-workflow-template/
├── templates/
│   ├── tech_stack.yaml
│   ├── context_map.json
│   ├── features.json
│   ├── decisions_log.md
│   ├── progress_logs.txt
│   ├── test_report.json
│   ├── distribution_sheet.md
│   ├── integration_checklist.md
│   └── contract_docs/
│       └── module-contract.example.yaml
├── prompts/
│   ├── architect.prompt.md
│   ├── feature-unit.prompt.md
│   ├── fastapi-web-feature.prompt.md
│   └── integrator.prompt.md
└── sop/
    ├── agent-orchestration.md
    ├── distribution-and-handoff.md
    └── release-governance-v1.1.md
```

## 使用步骤（最小闭环）

1. 复制 `templates/` 到你的项目根目录。
2. 先填 `tech_stack.yaml`、`context_map.json`、`contract_docs/`。
3. 用 `features.json` 拆分任务并写 DoD。
4. 按 `prompts/` 启动 Architect / Feature Unit / Integrator。
5. 按 `sop/` 执行验收与分发。

## Topology Gate 触发点（强制）

- Feature Unit 提交前必须执行一次模块级门禁，产出并附带：
  - `reports/topology-gate-result.json`
  - `reports/topology-gate.sarif`
  - `reports/metrics/topology-gate-metrics.json`
- Integrator 合并前必须执行一次集成级门禁：
  - `gate_decision=block`：禁止合并，回流原 Feature Unit
  - `gate_decision=warn`：按观察窗策略执行并记录告警
  - `gate_decision=pass`：允许进入发布/交接阶段
- 交付报告必须包含：`gate_decision`、`policy_version`、`decision_reason`。

## 与 Skill 的关系

模板包解决“文件与流程资产”的标准化；  
Skill 解决“Agent 在对话中如何自动按标准执行”。

建议同时使用：

- 模板包：项目级资产沉淀
- Skill：执行策略自动化

项目级 Skill 已放在：

- `.cursor/skills/enterprise-ai-workflow/SKILL.md`

## 仓库内单一事实来源（SpecAudit）

本仓库根目录另提供全局索引与 Agent 入口（与上文模板互补）：

- **`docs/workflow-canonical.md`**：阅读优先级与路径索引（canonical）
- **`AGENTS.md`**：简短导航
- **`.cursor/rules/workflow-canonical.mdc`**：Cursor 持久规则（`alwaysApply: true`）
