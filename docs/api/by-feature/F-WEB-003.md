# F-WEB-003 — 味之轩 M5：HTTP 全链路验收基线

## Summary

**POST `/v1/audit/qualifications`**（multipart zip）与 **`inspect_bundle_from_zip.py`** 在 **同一 env** 下 **`audit_result` 对照**；**§5 迭代表** 记录 `audit_id`、verdict、主要 violations。

本轮基线（2026-03-27）已落地：`workspace/data/味之轩材料.zip` 在本地 `scripts/serve_web.py` 运行环境下完成一次完整对照。

## Acceptance Baseline (M5)

- 环境确认：`SPECAUDIT_ALIYUN_OCR_ENABLED=1`、`SPECAUDIT_VLM_ENABLED=1`，进程内解析为 `AliyunStructuredOcrClient` + `OpenAiVisionExtractor(真实)`。
- Inspect（ETL）摘要：总 `35` 条 extraction；`unknown=15`，`business_license=1`，`id_card=2`，其余含 `financial_statement` / `tax_*` / `transaction_chain_document`。
- HTTP（同 zip）结果：`status=200`，`audit_id=a3ab3618-5c63-45d7-941d-b02e903b0d84`，`verdict=fail`，`rule_violations=10`。
- 主要违规 rule_id：`PLAN-3.2.1-1.1`、`PLAN-3.2-G3`、`PLAN-3.2.1-2.2`、`PLAN-3.2.1-3.1`、`PLAN-3.2.1-3.2`、`PLAN-3.2.1-3.3`。
- 对照结论：HTTP 失败原因与 Inspect 观察一致，当前阻塞集中在 M（材料合并口径）与 V（规则命中）侧，不属于 web 路由可单独消除的问题。

## Contract

- 与 `openapi.yaml`、`frontend-integration.zh-CN.md` 一致；仅 web 编排与文档。
- **前端 POV（2026-03-30）**：`frontend/` 支持单次与 **多 zip 串行批量**、**`audit_depth` 粗筛（p0_gate）**、**JSON 导出**（单次与合并报告）；登记见 **`docs/api/frontend-integration.zh-CN.md` §6.8**。

## Test Plan

- `python scripts/inspect_bundle_from_zip.py --env-only`
- `python scripts/inspect_bundle_from_zip.py workspace/data/味之轩材料.zip`
- `POST /v1/audit/qualifications`（multipart `archive=<同一 zip>`）
- `pytest tests/web/**`；手工浏览器快照记入 `docs`。

---

**未覆盖其他 Feature；合并由 Integrator 负责。**
