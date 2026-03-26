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
| `features.json` | F-ETL-001～F-SKL-002 + `quality_gates` / `trigger_scope` |
| `decisions_log.md` | D-POV-001 … **D-POV-007** |
| `distribution_sheet.md` | Assignment A～F |
| `integration_checklist.md` | 含阶段二勾选项 + 集成/TG 清单 |
| `test_report.json` | 质量门禁占位 |
| `progress_logs.txt` | 线性日志 |
| `reports/`（**仓库根目录**，非 `workspace/reports/`） | Topology Gate 产物；POV 无图引擎时可为占位，见 `decisions_log` **D-POV-008** |

## 下一步（阶段三 — Feature Unit）

1. 按 `distribution_sheet.md` **Assignment A / B** 并行开发；加载 `enterprise-ai-workflow-template/prompts/feature-unit.prompt.md`。
2. 契约变更须先改 `workspace/contract_docs/` 并记 `decisions_log`；**不得破坏** D-POV-007 冻结基线中 F-ETL-001/F-RSN-001 已承诺语义（除非新 D-xx + 契约 PR）。
3. 总览见 **`workspace/docs/计划书.md`** §4。
