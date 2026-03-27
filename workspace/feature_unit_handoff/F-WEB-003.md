# F-WEB-003 — 会话首条消息（全文复制）

你是 **Feature Unit**，**仅**负责 **`F-WEB-003`**，模块 **`web`**。

## 硬约束

- 只在 **web** `owned_paths` 内改动：`src/specaudit/web/**`、`tests/web/**`；编排层 **不** 实现 ETL/Reasoning 业务逻辑（调用 `extract_qualification_bundle`、`audit_from_reasoning_input` 即可）

## 任务

**味之轩迭代 M5**：在 **`scripts/serve_web.py` + `frontend`** 与 **`env.aliyun` / `env.volcengine`** 就绪环境下，完成 **POST `/v1/audit/qualifications`（multipart zip）** 与 **`python scripts/inspect_bundle_from_zip.py ...`** 的 **对照验收**——将 **`audit_id`、`verdict`、主要 `rule_violations`** 写入 **`workspace/docs/味之轩ETL全链路验收与迭代计划.md` §5 迭代表**，并更新 **`docs/api/by-feature/F-WEB-003.md`**。

## 必读

1. `workspace/features.json` → **F-WEB-003**
2. **`workspace/docs/味之轩ETL全链路验收与迭代计划.md`** §6 命令、§5 表
3. **`docs/api/GEMINI_FRONTEND_PROMPT.md`**（超时、CORS、端口）
4. 建议在 **F-ETL-005～007、F-WEB-004、F-RSN-009** 联调后再标 **done**

## 依赖

- **F-WEB-001**（HTTP 面存在）

## 与通用 Prompt 的配合

1. **`docs/api/FEATURE_UNIT_PROMPT.md`** → **`F-WEB-003`**
2. **`feature-unit.prompt.md`** → **`[MODULE_ID]`** = **`web`**

## 文档

- **`docs/api/by-feature/F-WEB-003.md`**

---

## 交付报告（可复制给 Integrator）

- **Feature ID**: `F-WEB-003`
- **文档交付**:
  - `workspace/docs/味之轩ETL全链路验收与迭代计划.md` §5 迭代表（扩展列：`audit_id`、`verdict`、主要 `rule_violations`；**2026-03-27** 快照）
  - `docs/api/by-feature/F-WEB-003.md` — M5 基线、命令清单
- **基线摘要（2026-03-27，`workspace/data/味之轩材料.zip`）**:
  - **audit_id**: `a3ab3618-5c63-45d7-941d-b02e903b0d84`
  - **verdict**: `fail`
  - **主要 rule_id**: `PLAN-3.2.1-1.1`、`PLAN-3.2-G3`、`PLAN-3.2.1-2.2`、`PLAN-3.2.1-3.1`、`PLAN-3.2.1-3.2`、`PLAN-3.2.1-3.3`
  - **Inspect**: `unknown=15`，`business_license=1`（非 stub），总 extraction **35**
- **Topology Gate**:
  - **gate_decision**: `pass`
  - **policy_version**: `topology_assets_pack_20260316_163932`
  - **run_id**: `2af6072a-58c0-411f-a57d-eca27b27da50`
  - **artifacts**: `reports/topology-gate-result.json`、`reports/topology-gate.sarif`、`reports/metrics/topology-gate-metrics.json`
  - **by_feature_doc**: `docs/api/by-feature/F-WEB-003.md`
