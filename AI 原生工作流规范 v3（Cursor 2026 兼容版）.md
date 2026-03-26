# AI 原生工作流规范 v3：上下文闭环引擎（Cursor 2026 兼容版）

本规范以“上下文闭环”为核心，目标是降低多 Agent 协作中的信息损耗，提升交付稳定性与可追溯性。  
v3 保留原方法论，去除对特定模型版本和平台术语的强绑定，适配当前 Cursor 的模式化协作与子代理工作流。

**单一事实来源索引**：执行顺序、模板路径、Skill 与 **Topology Gate** 的强制对齐方式以 **[`docs/workflow-canonical.md`](docs/workflow-canonical.md)** 为准；本文负责方法论与角色叙述。已废止的 v2.5 说明见 [`archive/workflow-spec-v2.5-superseded.md`](archive/workflow-spec-v2.5-superseded.md)。

---

## 核心哲学（保持不变）
1. **上下文闭环（Context Closure）**：共享同一逻辑背景的任务（实现、测试、接口更新）尽量在同一会话内完成闭环。
2. **状态驱动（State-Driven）**：跨会话协作以文件状态为准，不依赖口头传话。
3. **隔离优先（Isolation First）**：仅在上下文可物理隔离时拆分为多个会话并行执行。
4. **可验证终止（Verifiable Termination）**：每个协作单元必须有明确、可机器校验的结束条件。

---

## 角色与 Cursor 能力映射（v3）

| 角色 | 核心职责 | Cursor 映射 |
| :--- | :--- | :--- |
| **Architect** | 需求拆分、契约边界、技术决策 | `Plan` 模式（方案推演与约束定义） |
| **Feature Unit** | 单模块实现 + 测试 + 文档同步 | `Agent` 模式（闭环交付） |
| **Integrator** | 跨模块集成、冲突处理、验收收口 | 主会话统筹 + 必要时子代理并行 |

说明：角色是“能力视角”而非“固定人设”，可由同一操作者在不同阶段切换承担。

---

## 阶段执行流（v3）

### 第一阶段：规划与边界锁定（Planning）
1. 生成 `tech_stack.yaml`，明确运行时、依赖策略、编码标准。
2. 生成/更新 `context_map.json`，标注模块边界与交互点。
3. 在 `contract_docs/` 定义模块契约（OpenAPI/JSON Schema/接口约定）。
4. 产出 `features.json`，写明任务拆分与 DoD。

### 第二阶段：任务初始化（Alignment）
1. 进行环境自检（依赖、脚本、测试框架可用性）。
2. 对每个 Feature Unit 绑定输入上下文、输出物和质量门禁。
3. 冻结本轮契约基线，避免开发中途接口漂移。

### 第三阶段：功能单元闭环开发（Execution）
1. Feature Unit 只加载本模块最小必要上下文（契约 + 局部代码 + 相关测试）。
2. 在同一会话中完成实现、测试与文档同步更新。
3. 通过质量门禁后，输出结构化结果（变更摘要 + 测试结果 + 风险项）。

### 第四阶段：集成与验收（Integration）
1. Integrator 执行契约一致性检查与集成测试。
2. 对失败项回流到对应 Feature Unit，不在集成层“临时打补丁”。
3. 合并后更新决策与状态文件，形成可迁移上下文包。

---

## 项目资产分层（v3）

### A. 必需资产（强制）
- `contract_docs/`：模块间强约束契约（接口、数据结构、错误码约定）。
- `decisions_log.md`：关键决策记录（Context -> Options -> Choice -> Rationale）。

### B. 推荐资产（默认开启）
- `tech_stack.yaml`：技术栈与规范基线。
- `context_map.json`：上下文边界与依赖图谱。
- `features.json`：任务状态机与 DoD。

### C. 可选资产（按团队成熟度）
- `progress_logs.txt`：线性开发日志（当 CI/PR 记录不足时启用）。
- `test_report.json`：机器可读测试摘要（多 Agent/自动化验收时推荐）。

---

## 协作规约（v3）

### 1) 隔离规则
- Feature Unit 默认不跨模块改动；如需跨模块，先更新契约并记录决策。
- 接口变更必须与 `contract_docs/` 同步提交。

### 2) 通信规则
- 跨会话协作统一走“Read -> Process -> Write”文件流。
- 日志只暴露接口级信息，避免泄漏无关内部实现细节。

### 3) 质量门禁（替代“100% 测试通过”硬约束）
- 受影响范围内单元测试通过。
- lint/typecheck 通过（如项目启用）。
- 契约与文档完成同步更新。
- 对高风险改动提供最小回归验证记录。

---

## 终止条件（v3）

- **Feature Unit 终止条件**：  
  `Scope tests pass AND Contract/Docs synced AND Lint/Typecheck pass(if enabled)`  
  若走本仓库 **企业模板链**（见 [`docs/workflow-canonical.md`](docs/workflow-canonical.md)），还须满足下文 **「Topology Gate 与本仓库」** 所列证据与决策字段。

- **Integrator 终止条件**：  
  `Integration checks pass AND Decisions/State files updated`  
  同上，采用企业模板链时须在合并前完成集成级 Topology Gate 且非 `block`（细则见模板 README）。

---

## 迁移与长期维护（模型中立）

迁移时输出“上下文包”，不绑定特定模型提供商：
1. `tech_stack.yaml`
2. `context_map.json`
3. `contract_docs/`
4. `decisions_log.md`
5. （可选）`features.json`、`test_report.json`、`progress_logs.txt`

任何支持代码理解与检索的模型均可基于该上下文包生成部署、接手与重构方案。

---

## Topology Gate 与本仓库（强制对齐）

在采用本仓库的 **`enterprise-ai-workflow-template`** 时，除上文「质量门禁」外，还须满足模板规定的 **Topology Gate**：Feature Unit 在交付前、Integrator 在合并前各执行对应级别门禁；交付物中须包含 `gate_decision`、`policy_version`、`decision_reason` 及约定路径下的报告文件（如 `reports/topology-gate-result.json` 等）。细则见 **[`enterprise-ai-workflow-template/README.md`](enterprise-ai-workflow-template/README.md)** 中「Topology Gate 触发点（强制）」及同目录下 `sop/`、`prompts/`。

---

## Cursor 实战提示词（v3）

### 启动单模块开发
> 你现在负责一个 Feature Unit。  
> 请只基于以下上下文工作：`context_map.json` 中模块 [模块名]、对应 `contract_docs/`、相关代码与测试。  
> 在本会话内闭环完成：实现、测试、文档同步。  
> 完成前必须自检质量门禁：受影响测试、lint/typecheck（如启用）、契约一致性。  
> 最后输出：变更摘要、测试结果、剩余风险、建议集成步骤。

### 启动集成验收
> 你现在负责 Integrator。  
> 请验证各 Feature Unit 交付物的契约一致性与集成结果。  
> 若失败，按模块回流，不做跨模块临时修补。  
> 通过后更新 `decisions_log.md` 与状态文件，并给出可执行的合并与回归建议。
