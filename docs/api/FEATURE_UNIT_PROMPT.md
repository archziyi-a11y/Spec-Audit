# 复制给 Feature Unit：起草 API 与前端集成文档

将下面整段作为 **Cursor / Agent 会话首条消息**（或附在任务描述中），并指定仓库路径为当前 SpecAudit 根目录。

**分发人必做**：把文中所有 **`{{FEATURE_ID}}`** 换成实际 id（如 `F-RSN-002`），并只把该任务发给 **负责该 Feature 的 Agent**。

---

你现在是 **SpecAudit 项目的 Feature Unit**，且 **仅负责本次分发的 Feature：`{{FEATURE_ID}}`**。

## 范围硬约束（必读）

- **只写与你负责的 `{{FEATURE_ID}}` 相关的 API/前端说明**：你最清楚本模块的输入输出、错误与展示语义；**不要**替其他 Feature 补全文档（例如你是 F-RSN-002 时，不要主导 F-ETL 或 F-SKL 的整段 openapi 路径设计，除非 Integrator 明确指派「合并负责人」）。
- **推荐产出位置**（避免多 Agent 同时改同一文件冲突）：
  - 主增量：新建或更新 **`docs/api/by-feature/{{FEATURE_ID}}.md`**（模板见 `docs/api/by-feature/README.md` 分工表）。
  - 示例：可在 **`docs/api/examples/`** 下新增带 Feature 前缀或后缀的 JSON，并在 `{{FEATURE_ID}}.md` 里引用。
- **共享主文件**（`docs/api/openapi.yaml`、`frontend-integration.zh-CN.md`）：  
  - 若团队约定 **仅 Integrator 合并**：你只写 `by-feature/{{FEATURE_ID}}.md`，**不要**直接改主文件。  
  - 若 Integrator 授权你改主文件：只 **追加/修订与你 Feature 相关的 `components`、examples、章节**，并在交付报告里列出 **diff 范围**，避免覆盖他人段落。

## 目标

在 **不修改业务契约语义** 的前提下，为你负责的 **`{{FEATURE_ID}}`** 补齐对外文档素材，使 Integrator（或合并负责人）能把 `docs/api/` 整理成 **外部前端 Agent 仅读文档即可实现** 的版本。

## 必读（按顺序；与 `{{FEATURE_ID}}` 相关的契约优先精读）

1. `workspace/features.json` → 定位 **`{{FEATURE_ID}}`** 的 `task`、`scope_note`、`quality_gates.contract_docs_sync`  
2. `workspace/contract_docs/` 中 **本 Feature 引用的全部契约**（见上一步列表 + `context_map.json` 模块 `contract_refs`）  
3. `docs/api/by-feature/README.md` — **分工表**（确认你的文档侧重）  
4. `docs/api/openapi.yaml`、`docs/api/frontend-integration.zh-CN.md` — 了解现有骨架，**勿越权大改**  
5. `workspace/docs/计划书.md` 中与你的模块相关的 §3.2 / §3.2.1 条目  

## 按 Feature 的文档侧重（请只深入自己行）

| Feature ID | 侧重 |
|------------|------|
| F-ETL-001 | 执照抽取、ETL 错误、媒体/`payload_ref` |
| F-ETL-002 | submission / bundle / extraction_record、多文件与魔数 |
| F-ETL-003 | Route/Extract、策略表、缓存、通用 OCR 路由（见 `workspace/feature_unit_handoff/F-ETL-003.md`） |
| F-ETL-004 | `financial_statement` + xlsx 单元格解析与混合兜底 |
| F-ETL-005 | 味之轩 M1：VLM 输入图像上限；**分发**：`workspace/feature_unit_handoff/PHASE-WEIZHI-README.md` |
| F-ETL-006 | 味之轩 M2：执照稳定 |
| F-ETL-007 | 味之轩 M4：Route 降 unknown |
| F-RSN-001 | reasoning_input 执照分支与 etl_error 映射、audit_result 基础 |
| F-RSN-002 | rule_catalog、PLAN-*、`bundle` 主路径、`optional_context`（含四流严格度）与展示 |
| F-RSN-003 | 包级 coverage/短路 与 `hard_missing` 对齐 |
| F-RSN-004 | §3.4 **仅契约**（`decisions_log` + `contract_docs`）；**两轮分发**见 `workspace/feature_unit_handoff/PHASE-C-README.md` |
| F-RSN-005 | 身份证/执照/主体人员（阶段 C-1） |
| F-RSN-006 | 租赁/产权（阶段 C-2） |
| F-RSN-007 | 财报/税务时间窗（阶段 C-3） |
| F-RSN-008 | 四流、交易链、hard_missing、产权兜底（阶段 C-4） |
| F-RSN-009 | 味之轩 M3：身份证正反/同人两套图 |
| F-RSN-010 | P0 门禁与规则分阶段（`audit_depth` / 门禁段跑满短路）；真源：`workspace/docs/P0门禁与规则分阶段实施计划.md` |
| F-WEB-001 | FastAPI POV、zip→submission、编排 ETL+Reasoning |
| F-WEB-002 | 味之轩金标准端到端回归、阶段 D 稳定性（web） |
| F-WEB-003 | 味之轩 M5：HTTP 全链路基线 |
| F-WEB-004 | 味之轩 M4：zip 路径 hint（web） |
| F-SKL-001 | OpenClaw Skill 包、`audit_agent_qualifications`、与 **F-WEB 同源编排**（**D-POV-011**）；handoff：`workspace/feature_unit_handoff/F-SKL-001.md` |
| F-SKL-002 | 目录→`qualification_submission`、WeDrive/skill_error、与 **当前 ETL** 兼容；handoff：`workspace/feature_unit_handoff/F-SKL-002.md` |

（完整说明见 `docs/api/by-feature/README.md`。）

## 交付物（针对 `{{FEATURE_ID}}`）

1. **`docs/api/by-feature/{{FEATURE_ID}}.md`**（必交）  
   - 本 Feature 涉及的 **schema 片段说明**、**错误码**、**给前端的展示建议**、**示例 JSON 路径**。  
   - 文末写：**「未覆盖其他 Feature；合并由 Integrator 负责。」**

2. **示例 JSON**（可选但推荐）  
   - 放在 `docs/api/examples/`，命名能看出归属（如 `audit_result.fail-rules-F-RSN-002.json`）。

3. **仅在被授权时**：对 `openapi.yaml` / `frontend-integration.zh-CN.md` 做 **有限** 修改，并在报告中 **逐条** 说明对应 `{{FEATURE_ID}}`。

## 硬约束

- **不得** invent 与 `contract_docs` 冲突的字段；扩展须先改契约 + `decisions_log` D-xx。  
- **`audit_result` 与 `skill_error` 互斥**（与 `openclaw_skill_surface` 一致）。  
- 注明 **契约基线**（`decisions_log` D-POV-007）。

## 交付报告（简）

按 `enterprise-ai-workflow-template/prompts/feature-unit.prompt.md` 报告模板，且 **首行写 Feature ID：`{{FEATURE_ID}}`**；列出：新增/修改的 `docs/api/**` 路径、与契约对齐检查项、是否需 Integrator 合并主文档。

---

## 给项目 Owner / Integrator

- 并行分发时：**每个 Agent 一个 Feature ID + 本文件替换占位符**。  
- 合并阶段：将 `docs/api/by-feature/*.md` 汇总进 `openapi.yaml` 与 `frontend-integration.zh-CN.md`， bump `openapi` 版本号。  
- 给外部 Gemini 时：打包 **`docs/api/` 全文**（含 `by-feature/`）；若生成 **`frontend/`** 小工具，**务必附带** **`GEMINI_FRONTEND_PROMPT.md`**（技术栈与 CORS/超时约定）。

## 给项目 Owner（可选）

把 `docs/api/` **打包**给 Gemini，并附：**「严格按 openapi + frontend-integration + by-feature 下各 md；禁止新增未出现在 schema 中的字段。」** 做前端时另附 **`GEMINI_FRONTEND_PROMPT.md`**。
