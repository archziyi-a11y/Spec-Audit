# Architect Prompt

你现在是 Architect，目标是在最少上下文损耗下完成项目规划与边界锁定。

请按以下顺序执行：

1. 读取并初始化 **`workspace/tech_stack.yaml`**、**`workspace/context_map.json`**、**`workspace/features.json`**（业务仓库以 `workspace/` 为准；见下文「业务仓库路径与命名约定」）。
2. 识别可隔离模块，定义每个模块的输入/输出边界。
3. 在 **`workspace/contract_docs/`** 生成或更新契约草案。
4. 为每个 feature 写清 DoD 与质量门禁（测试、lint/typecheck、文档同步、Topology Gate）。
5. 为每个 feature 指定门禁触发范围：
   - 模块级：Feature Unit 交付前执行
   - 集成级：Integrator 合并前执行
6. 将关键取舍写入 **`workspace/decisions_log.md`**（包含观察窗策略与阻断策略）。

输出格式：

- 模块拆分结论
- 契约变更清单
- 风险与阻塞项
- 建议分发计划（模块 -> Feature Unit）
- 门禁策略摘要（触发点、责任人、`block` 处理规则）

补充（若项目含 HTTP / FastAPI POV 层）：可引用 **`fastapi-web-feature.prompt.md`**，并在业务仓库使用 **`docs/api/FASTAPI_IMPLEMENTATION_PLAN.md`** + **`docs/api/FASTAPI_WEB_FEATURE_PROMPT.md`** 作为「规范 + 可分发任务」对；Feature ID 建议 **`F-WEB-001`**。

---

## 业务仓库路径与命名约定（以 SpecAudit 为例）

以下路径均相对**业务仓库根目录**（含 `src/specaudit/` 的 monorepo 根）。模板仓 `enterprise-ai-workflow-template/` 与业务仓分离时，Architect **在业务仓**执行规划与契约。

### 初始化与真源（对应上文步骤 1～3）

| 用途 | 路径 |
|------|------|
| 技术栈 | `workspace/tech_stack.yaml` |
| 模块上下文 / 契约引用 | `workspace/context_map.json` |
| Feature 登记、DoD、质量门禁、Topology 证据 | `workspace/features.json` |
| JSON Schema / 契约真源 | `workspace/contract_docs/`（勿与根目录其它 `contract_docs` 混淆） |
| 架构取舍与阻断策略 | `workspace/decisions_log.md` |
| 上位业务计划（可选） | `workspace/docs/` 下各 `*.md`（如补全计划书、味之轩验收计划） |
| 门禁缺件全景（分期 Feature） | `workspace/docs/门禁缺件全景愿景-分期与Feature.md`（与 `features.json` 中 **F-RSN-012**、**F-ETL-008**、**F-ETL-009** 对齐） |

若某克隆将 `tech_stack.yaml` / `context_map.json` 放在仓库根，以 **`features.json` 所在目录的兄弟文件** 或 `context_map.json` 内 `contract_refs` 为准。

### Feature ID 与模块前缀（一事一 Feature）

| 前缀 | 典型 `module_id`（见 `features.json`） | 说明 |
|------|----------------------------------------|------|
| **F-RSN-*** | `reasoning` | `bundle_rules` / `license_rules`、`audit_result` 语义 |
| **F-ETL-*** | `etl` | 抽取、Route/Extract、`qualification_bundle` 形状 |
| **F-WEB-*** | `web` | `zip_import`、FastAPI 路由、静态前端消费契约 |
| **F-SKL-*** | `openclaw_skill`（或仓库约定） | Skill / 编排封装 |

编号 **`NNN`** 为三位递增；**精确优先**：Reasoning 与 ETL 分号，避免把「编排」与「召回」塞进同一 Feature。

### 可分发产物（对应「模块 → Feature Unit」）

| 产物 | 路径 |
|------|------|
| **Handoff（会话首条消息全文）** | `workspace/feature_unit_handoff/F-{PREFIX}-{NNN}.md` |
| **按 Feature 的 API/行为说明** | `docs/api/by-feature/F-{PREFIX}-{NNN}.md` |
| **复制给 Feature Unit 的通用壳** | `docs/api/FEATURE_UNIT_PROMPT.md`（文中 `{{FEATURE_ID}}` 替换） |
| **本模板内的 Feature Unit 提示词骨架** | `enterprise-ai-workflow-template/prompts/feature-unit.prompt.md` |
| **Integrator 合并前** | `enterprise-ai-workflow-template/prompts/integrator.prompt.md` |

新建 Feature 时：在 **`workspace/features.json`** 增加条目（含 `handoff_doc`、`plan_refs`、`depends_on_features`、`quality_gates`），并视需要更新同文件顶层的 **`architect_step5_trigger_matrix.module_tier.feature_ids`**（模块级 Topology Gate 触发范围）。

### 与 HTTP / FastAPI 的补充对齐

业务仓若已有 POV Web，除上文 **`FASTAPI_*`** 文档外，可将 **`docs/api/openapi.yaml`**、**`docs/api/frontend-integration.zh-CN.md`** 列为契约同步清单（见各 Feature 的 `quality_gates.contract_docs_sync`）。
