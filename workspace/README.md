# SpecAudit — 业务工作区（POV）

本目录为 **代理商资质自动化审核** 的项目根：企业工作流模板资产已按 `enterprise-ai-workflow-template/README.md` 落地。

## 阶段二（任务初始化）— 已完成

| 项 | 说明 |
|----|------|
| **Python 工程** | 仓库根目录 `pyproject.toml`、`src/specaudit/{etl,reasoning,openclaw_skill}/`、`tests/**` |
| **自检命令** | `pip install -e ".[dev]"` → `pytest tests` → `ruff check src tests` → `mypy src/specaudit` |
| **拓扑门禁可选依赖** | `pip install -e ".[dev,topology]"` — 含 networkx、rich、typer、PyYAML、jsonschema（与 `tech_stack.yaml` topology_gate 一致；pydantic 已在主依赖） |
| **契约基线** | `CONTRACT_BASELINE_POV_2026-03-25`，见 `decisions_log.md` **D-POV-007**（`contract_docs/` 文件枚举） |
| **分发** | `distribution_sheet.md` 与 `features.json` 对齐（A～F） |

## 已就位资产

| 文件 | 说明 |
|------|------|
| `tech_stack.yaml` | Python / Pydantic / pytest / ruff 等基线 |
| `context_map.json` | 三模块与 `requirements_refs` → `docs/计划书.md` |
| `contract_docs/` | 契约全集（含 submission/bundle、rule_catalog 等） |
| `features.json` | **F-ETL-003 / F-ETL-004 / F-RSN-003 / F-WEB-002** 已为 **`done`**；**F-RSN-004** 已为 **`done`**；**F-RSN-005～008** 见各条 `status`；**味之轩迭代** **F-ETL-005～007、F-WEB-004、F-RSN-009、F-WEB-003** 为 **`todo`**；**F-SKL-001 / F-SKL-002** 仍为 **`todo`** |
| `feature_unit_handoff/` | 可复制会话首条消息；**阶段 C**：`PHASE-C-README.md`；**味之轩**：`PHASE-WEIZHI-README.md` |
| `docs/补全计划书.md`、`docs/重构计划书.md` | 业务补全与 ETL 编排重构真源 |
| `decisions_log.md` | D-POV-001 … **D-POV-007** |
| `distribution_sheet.md` | Assignment A～F |
| `integration_checklist.md` | 含阶段二勾选项 + 集成/TG 清单 |
| `test_report.json` | 质量门禁占位 |
| `progress_logs.txt` | 线性日志 |
| `reports/`（**仓库根目录**，非 `workspace/reports/`） | Topology Gate 产物；POV 无图引擎时可为占位，见 `decisions_log` **D-POV-008** |

## 下一步（集成与业务真源）

1. **Integrator / Skill**：优先 **`F-SKL-001`** 与 **`F-SKL-002`**（`feature_unit_handoff/F-SKL-001.md`、`F-SKL-002.md`）；对齐 **`decisions_log` D-POV-011**（复用 `specaudit.web` 编排，不双写 bundle）。
2. **Architect / Reasoning**：**F-RSN-004** 已收口；可并行推进 **`F-RSN-005～008`**（实现 Reasoning，必读 **D-RSN-004-***）；索引 **`feature_unit_handoff/PHASE-C-README.md`**。
3. **阶段 E（验证）**：在 1、2 就绪后，再做 **真实味之轩 zip** 环境级验收（见《补全计划书》阶段 E、D-POV-011）。
4. 通用 Feature Unit 分发：在 `features.json` 选 **`id`** → 打开 **`feature_unit_handoff/{FEATURE_ID}.md`** 全文复制 → 贴 `enterprise-ai-workflow-template/prompts/feature-unit.prompt.md`（**`[MODULE_ID]`**）→ `docs/api/FEATURE_UNIT_PROMPT.md`（**`{{FEATURE_ID}}`**）。
5. 契约变更须先改 `workspace/contract_docs/` 并记 `decisions_log`；**不得破坏** D-POV-007 已承诺语义（除非新 D-xx + 契约 PR）。
6. 总览见 **`workspace/docs/计划书.md`** §4；**`docs/补全计划书.md`**、**`docs/重构计划书.md`**。
