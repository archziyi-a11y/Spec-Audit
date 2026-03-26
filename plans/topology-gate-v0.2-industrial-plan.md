# Topology Gate v0.2 工业化计划书（解耦增强版）

## 0. 文档元信息

- 项目：`topology_assets_pack_20260316_163932 copy`
- 目标版本：`v0.2a -> v0.2b`
- 计划类型：独立模块工业化（Topology Gate）
- 方法论基线：上下文闭环 + 状态驱动 + 契约优先 + 可验证终止
- 计划状态：`draft-ready`

---

## 1. 背景与目标

当前 Topology Gate 已具备基础独立运行能力（CLI、测试、CI 可执行），但仍存在“从 Prometheus 拆分”带来的技术债。为保证工业接入稳定性，本计划采用双层目标：

### 1.0 双层目标（Two-Layer Goals）

#### Layer A：独立化目标（v0.2a，前置）
1. 模块边界纯化：Topology Gate 不依赖 agents/mcp/frontend 运行链路
2. 最小运行面：最小依赖、稳定 CLI、可安装包与可重复测试

#### Layer B：治理能力目标（v0.2b，主目标）
1. 标准输出格式（`gate_decision: pass/warn/block` + machine-readable schema）
2. baseline / suppressions（减少历史债务噪音，支持治理）
3. SARIF 输出（对接企业审计平台与 PR 注释系统）

### 1.1 v0.2 成功定义（Success Criteria）

- 不依赖旧 Prometheus 运行链路即可完成拓扑审计全流程。
- 独立 CLI/CI 在干净环境可复现运行，且依赖面最小化。
- 任何一次扫描都能产出统一结果对象（JSON），并通过 schema 校验。
- 历史问题可被 baseline 吸收，仅新增问题触发高等级告警。
- 支持输出 SARIF 文件并被 CI 上传（或预留上传接口）。
- CI 门禁策略明确：`pass/warn/block` 与退出码一致。

---

## 2. 范围与非目标

### 2.1 本期范围（In Scope）

- 旧系统耦合剥离（运行链路、导入链路、依赖链路）
- Topology Gate 独立接口稳定化（CLI/exit code/可安装）
- 结果模型标准化
- 规则判定策略抽象（policy）
- baseline/suppressions 机制
- SARIF 映射与文件输出
- CI 门禁联动和测试补齐

### 2.2 非目标（Out of Scope）

- 代码级 AST 安全审计（SAST）全量能力
- 多语言代码图自动构建
- 可视化前端平台

---

## 3. 角色分工（符合工作流规范）

- **Architect**
  - 定义 Debt Burn-down Lane（债务燃尽泳道）和边界契约
  - 定义结果契约、门禁策略、抑制策略语义
  - 锁定目录结构与兼容策略
- **Feature Unit 0（Decoupling Lane）**
  - 清理旧系统耦合（模块导入、命令入口、依赖残留）
  - 保证 Topology Gate 的独立运行与测试稳定
- **Feature Unit A（Result Contract）**
  - 实现标准结果对象与 schema
  - 处理判定逻辑和输出一致性
- **Feature Unit B（Noise Governance）**
  - 实现 baseline/suppressions
  - 实现 fingerprint 与差异检测
- **Feature Unit C（SARIF Bridge）**
  - 实现 SARIF 映射与输出
  - 实现 CI 对接样例
- **Integrator**
  - 运行集成测试与回归
  - 先验收 FU-0，再放行 FU-A/B/C
  - 验收门禁行为、输出兼容与文档收口

---

## 4. 资产与目录规划

建议新增/更新资产如下：

- `plans/topology-gate-v0.2-industrial-plan.md`（本文件）
- `contracts/topology-gate-boundary.md`（边界契约：内核/适配/遗留）
- `schemas/topology-gate-result.schema.json`
- `config/topology-gate-policy.yaml`
- `baseline/topology-baseline.json`
- `suppressions/topology-suppressions.yaml`
- `reports/`（输出目录：json/sarif）
- `src/topology_gate/`（新增 v0.2 能力代码）
- `tests/`（新增 contract/noise/sarif 用例）
- `docs/debt-burndown.md`（技术债清理记录）

---

## 5. 执行路线图（高可行）

## Phase 0：独立化与技术债清理（Decoupling Lane，v0.2a）

### 目标

先完成“可独立、可复现、可维护”的基础形态，再叠加治理能力，避免功能叠加在遗留耦合之上。

### 交付物

- 边界契约：`contracts/topology-gate-boundary.md`
- 运行链路清单（保留/冻结/移除）
- 最小依赖声明与安装说明
- 独立 CLI 入口与稳定退出码矩阵
- 债务清理台账：`docs/debt-burndown.md`

### DoD

- Topology Gate 在无 Prometheus 其他模块环境可独立运行。
- 无隐式导入旧模块导致的运行时崩溃。
- 测试与 CI 不再依赖旧系统资产。
- 依赖最小集合可在干净环境一次安装通过。

---

## Phase 1：结果标准化（Result Contract）

### 目标

定义并落地统一输出结果，不再让下游自行解释原始 severity。

### 交付物

- `TopologyGateResult` 结构（建议字段）：
  - `version`
  - `run_id`
  - `timestamp`
  - `gate_decision` (`pass|warn|block`)
  - `severity`
  - `policy`
  - `violations`
  - `stats`
  - `artifacts`
- `schemas/topology-gate-result.schema.json`

### DoD

- JSON 输出可通过 schema 校验。
- `severity -> gate_decision` 映射有单测覆盖。
- CLI 输出与退出码一致。

---

## Phase 2：噪音治理（baseline/suppressions）

### 目标

将“历史债务”从“新增风险”中分离，控制误报噪音。

### 核心机制

1. violation fingerprint（稳定 ID）
2. baseline 对齐（历史问题白名单）
3. suppressions（带 `reason/owner/expires_at`）
4. 仅新增高危问题触发 `block`

### DoD

- 可区分 `new` vs `known` violations。
- suppression 过期行为正确。
- baseline 更新只能通过显式参数触发（防止误覆盖）。

---

## Phase 3：SARIF 桥接（生态接入）

### 目标

让 Topology Gate 输出可被企业平台直接消费。

### 交付物

- SARIF 输出器（`reports/topology-gate.sarif`）
- 规则映射（`ruleId`, `level`, `message`, `locations`, `fingerprints`）
- CI 上传流程样例（GitHub Actions 可先落模板）

### DoD

- SARIF 可被标准校验工具识别。
- CI 可以生成并保留 SARIF artifact。
- PR 流程中可消费（或完成可消费前置条件）。

---

## 6. `features.json` 对齐建议

建议在任务资产中新增以下 feature（示例）：

- `TG-200`：Decoupling Lane（边界清理与最小依赖）
- `TG-201`：标准输出与 schema
- `TG-202`：baseline/suppressions 机制
- `TG-203`：SARIF 输出与 CI 接线
- `TG-204`：集成验收与发布文档

每个 feature 必须有：

- owned paths
- contract 更新点
- 测试计划
- 回滚策略

---

## 7. 质量门禁（v0.2）

合并门禁建议：

- `decoupling contract checks`：通过（仅 `src/topology_gate` 为核心运行面）
- `unit tests`：通过
- `integration tests`：通过
- `schema contract tests`：通过
- `lint/typecheck`：通过（若启用）
- `sample outputs`：json + sarif 均可生成

门禁判定建议：

- `block`：未完成 Phase 0 前置门禁，或新增高危违规（或策略显式阻断）
- `warn`：仅中低危新增，或仅历史问题
- `pass`：无新增问题

---

## 8. 风险与缓解

- 风险：fingerprint 不稳定导致误判新增  
  缓解：固定排序 + 规范化字段 + 版本化算法

- 风险：baseline 被滥用导致真实问题被掩盖  
  缓解：基线更新需审查，记录变更人和理由

- 风险：SARIF 字段映射不完整  
  缓解：增加 SARIF contract tests 与样本回归

- 风险：策略阈值不适配不同团队  
  缓解：阈值外置到 policy 文件并支持环境覆盖

- 风险：拆分遗留代码回流导致边界再次污染  
  缓解：设置边界契约检查与目录 ownership，不通过即阻断

---

## 9. 终止条件（可验证）

- Decoupling Lane：边界契约达成，Topology Gate 可独立运行
- Result Contract：schema + CLI + 退出码全通过
- Noise Governance：baseline/suppressions 机制在回归样例上稳定
- SARIF：可生成、可被平台消费、CI 可保留产物
- 文档：README + 使用手册 + 策略说明已更新

当以上全部满足，`v0.2b` 进入 `release-candidate`。

---

## 10. 执行节奏建议（3 周）

- Week 1
  - D1-D3：Phase 0（解耦与技术债清理）
  - D4-D5：Result Contract 设计与实现

- Week 2
  - D1-D2：baseline/suppressions
  - D3-D4：SARIF 输出与 CI
  - D5：集成回归

- Week 3
  - D1-D2：稳定性修复与策略校准
  - D3：文档和发布准备
  - D4-D5：RC 验收与发布决策

---

## 11. 集成输出模板（建议）

每次集成后输出：

- 变更摘要（功能、策略、风险）
- 质量门禁结果（pass/warn/block）
- 新增/历史/抑制问题统计
- SARIF 产物路径
- 回滚点说明

以上作为 `Integrator` 的标准交付。
