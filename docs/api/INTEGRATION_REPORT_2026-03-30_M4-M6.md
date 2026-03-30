# Integration Report — M0/M4～M6 批次收口（Integrator）

**日期**：2026-03-30  
**角色**：Integrator（对齐 `enterprise-ai-workflow-template/prompts/integrator.prompt.md`）  
**范围**：`workspace/features.json` 模块级 Feature 中与 **规则保底 + 门禁缺件** 相关的一批交付；**不含**产品未签的 **F-RSN-013**。

---

## Overall result

**pass**（在「除 F-RSN-013 外全部 done + 本报告所列回归通过」前提下）

---

## Gate decision summary（模块级）

各已标 **done** 的 Feature 在 `features.json` 的 `topology_gate_evidence` 中均已具备 **`gate_decision`**、**`policy_version`**、**`decision_reason`**，并指向仓库根 **`reports/topology-gate-result.json`** / **`reports/topology-gate.sarif`** / **`reports/metrics/topology-gate-metrics.json`**（或与历史条目一致的占位策略说明）。

**说明**：历史上部分 Feature 使用 **标准 plan_tree 夹具** 或 **D-POV-008 占位**；与「SpecAudit 源码依赖图」非同一输入——已在各条 `decision_reason` 中注明，**不**在本报告重复摘抄每条 `run_id`。

---

## Conflict list（契约 / OpenAPI）

| 项 | 结论 |
|----|------|
| **`qualification_submission` per-file `document_type_hint` / `source_hint`** | `workspace/contract_docs/qualification_submission.schema.json` 与 **`docs/api/openapi.yaml`**（`SkillAuditRequest` / 示例）已可同时描述 JSON 路径；**未发现**与本批次交付矛盾的字段级冲突。 |
| **`openapi.yaml` `info.version`** | 当前 **`0.2.4-draft`**；若本批次尚有仅写在 `by-feature`、未反映进主 yaml 的段落，由后续 PR **按需 bump** 并合并描述。 |
| **by-feature 与主 OpenAPI** | Integrator 已按流程将对外语义以 **schema + openapi** 为准；`docs/api/by-feature/*.md` 作为 **分 Feature 索引**，不必逐字等于 yaml。 |

**当前无阻塞合并的契约冲突项**（若发现具体路径漂移，在本表下追加一行即可）。

---

## Rollback points / 保留策略

- **F-RSN-013**：保持 **`todo`**，**不**纳入本批次「全绿」定义；产品签期4后再做或 **`cancelled`** 并记 `decisions_log`。
- **M0 真值表**：以 **`workspace/data/routing-baseline/`** 与 **D-ETL-013-M0** 为回滚真源；改 `zip_import` 规则须同步改 `golden-*-m0.json` 与 `test_routing_baseline_truth.py`。

---

## Merge order（已发生或建议复述）

与 **`workspace/docs/规则保底与LLM增召回-全量实施计划.md` §8** 一致：

1. **F-ETL-013**（M0）  
2. **F-ETL-010**（M1+M2）  
3. **F-ETL-011**（M3）  
4. **并行**：**F-ETL-008**、**F-RSN-012**  
5. **F-ETL-009**  
6. **F-ETL-012**（与 008 联调）  
7. **F-WEB-005**  

---

## Regression checklist（本机执行记录）

| 命令 | 结果（本报告生成时） |
|------|----------------------|
| `python -m pytest tests/etl tests/reasoning tests/web -q` | **114 passed**, **2 skipped** |
| `python -m pytest tests/etl/test_routing_baseline_truth.py -q` | （建议 Integrator 每次改 zip 规则后必跑） |

**建议加跑**（若时间允许）：

- `python -m pytest tests/openclaw_skill -q`（Skill 与 web/etl 同源管线）  
- `ruff check src tests`、`mypy src/specaudit`（若 CI 已启用）

---

## 待办 / 下一动作

1. **`workspace/decisions_log.md`**：**已完成** — 已追加 **D-INT-M4M6-001**（链至本报告；**F-RSN-013** 选定 **维持 `todo`、待产品签期4**）。  
2. **`features.json`**：**F-RSN-013** 维持 **`todo`** 直至产品签；若取消则标 **`cancelled`** 并写 `decision_reason`。  
3. **对外交付**：若需给前端/外部 Agent，打包 **`docs/api/`** 全文（含 `by-feature/`、`openapi.yaml`、集成报告链接）。  
4. **集成级 Topology Gate**：**F-SKL-001/002** 已历史 done；本批次以 **模块级** 证据为主。若组织要求「合并后统一再跑一次 integration tier」，在 `topology_assets_pack_*` 按 SOP 执行并更新 **最新** `run_id` 写入 `decisions_log`。

---

## 引用

- Integrator 步骤模板：`enterprise-ai-workflow-template/prompts/integrator.prompt.md`  
- 分组与顺序：`workspace/docs/规则保底与LLM增召回-全量实施计划.md` §8  
- 收口决策记录：`workspace/decisions_log.md` **§ D-INT-M4M6-001**  
- 本报告路径：`docs/api/INTEGRATION_REPORT_2026-03-30_M4-M6.md`
