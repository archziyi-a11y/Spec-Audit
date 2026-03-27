# F-ETL-006 — 会话首条消息（全文复制）

你是 **Feature Unit**，**仅**负责 **`F-ETL-006`**，模块 **`etl`**。

## 硬约束

- 只在 **etl** `owned_paths` 内改动
- 契约：`business_license_schema`、`extraction_record` 等见 `features.json`
- `docs/api/by-feature/F-ETL-006.md`；模块级 Topology Gate

## 任务

**味之轩迭代 M2**（计划书 §4 M2）：**`business_license`** 在材料包中 **稳定产出** 非占位 `structured`——**阿里云结构化 OCR 优先**；失败再走 **VLM**（且应已受益于 **F-ETL-005** 大图策略）；`ETL_EXTRACT_FAILED` **可诊断**。

## 必读

1. `workspace/features.json` → **F-ETL-006**
2. **`F-ETL-005`** 合并后再开发或 rebase，避免 `bundle.py` 长期冲突
3. `bundle.py` 中 `_extract_by_route` 执照分支、`extract_license.py`

## 依赖

- **F-ETL-005** done（建议）。

## 与通用 Prompt 的配合

1. **`docs/api/FEATURE_UNIT_PROMPT.md`** → **`F-ETL-006`**
2. **`feature-unit.prompt.md`** → **`[MODULE_ID]`** = **`etl`**

## 文档

- **`docs/api/by-feature/F-ETL-006.md`**

---

## 交付报告（可复制给 Integrator）

- **Feature ID**: `F-ETL-006`
- **改动文件（核心）**:
  - `src/specaudit/etl/bundle.py` — `business_license` 分支：云 OCR 优先 → 失败回退 VLM，并写入 `fallback_warnings` / `primary_extractor:*`
  - `docs/api/by-feature/F-ETL-006.md` — 实现约定与交付记录
- **契约更新**: 无 schema 字段变更；仍为 `document_type` + `structured` / 失败 envelope。
- **行为摘要**:
  - 阿里云命中：`warnings` 含 `primary_extractor:aliyun_ocr`
  - 回退 VLM：根据原因追加 `aliyun_ocr_empty_fallback_vlm` / `aliyun_ocr_rasterize_failed_fallback_vlm` / `aliyun_ocr_unavailable_fallback_vlm`，成功回退后追加 `primary_extractor:vlm_fallback`
- **测试结果**（本地）:
  - `pytest tests/etl/test_qualification_bundle.py`：**14 passed**
  - `pytest tests/etl`：**25 passed**
- **Topology Gate**:
  - **gate_decision**: `pass`
  - **policy_version**: `topology_assets_pack_20260316_163932`
  - **decision_reason**: module_delivery：clean_simple 拓扑门禁通过（warn-as-pass）；F-ETL-006 云 OCR 优先与 VLM 回退可观测、tests/etl 已验证
  - **run_id**: `b805a08a-e8f3-4ad5-9ff7-31e49b38b5f6`
  - **artifacts**:
    - `reports/topology-gate-result.json`
    - `reports/topology-gate.sarif`
    - `reports/metrics/topology-gate-metrics.json`
  - **by_feature_doc**: `docs/api/by-feature/F-ETL-006.md`
- **风险与后续建议**:
  - 味之轩 zip **inspect** 与可用 `business_license` 计数建议在 Integrator 侧按 DoD 再跑一次（本交付以单测与 `warnings` 语义为主）。
  - 若生产环境云配额/限流增多，可依赖 `warnings` 中 `primary_extractor:vlm_fallback` 占比做监控。
