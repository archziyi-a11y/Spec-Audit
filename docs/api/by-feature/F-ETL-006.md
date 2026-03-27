# F-ETL-006 — 味之轩 M2：business_license 稳定抽取

## Summary

`qualification_bundle` 中 **`business_license`** 在味之轩材料下 **稳定可校验**、`structured` 非 stub；**阿里云 RecognizeBusinessLicense** 优先，失败 **VLM**（配合 **F-ETL-005**）。

实现约定：
- 先走云结构化 OCR，命中时 `warnings` 含 `primary_extractor:aliyun_ocr`。
- 云 OCR 为空/不可用/栅格化失败时回退 VLM，`warnings` 会记录回退原因并追加 `primary_extractor:vlm_fallback`。
- 回退仍失败时输出 `structured.etl_error`，并保持 `ETL_EXTRACT_FAILED` / `ETL_VLM_TIMEOUT` 可诊断。

## Contract

- `business_license_schema.json`、`extraction_record.schema.json`

## Test Plan

- `pytest tests/etl/**`

## 交付记录（实现轮）

**真源**：`workspace/docs/味之轩ETL全链路验收与迭代计划.md` §4 **M2**。

### `warnings` 可观测性（`business_license`）

| 场景 | 典型标记 |
|------|----------|
| 阿里云 RecognizeBusinessLicense 命中 | `primary_extractor:aliyun_ocr` |
| 云返回空，回退 VLM | `aliyun_ocr_empty_fallback_vlm` + `primary_extractor:vlm_fallback` |
| 栅格化失败，回退 VLM | `aliyun_ocr_rasterize_failed_fallback_vlm` + `primary_extractor:vlm_fallback` |
| 无云客户端，走 VLM | `aliyun_ocr_unavailable_fallback_vlm` + `primary_extractor:vlm_fallback` |
|（与路由等） | 仍合并 `route.warnings`（如 `kind_warnings`） |

契约字段不变：`document_type` + `structured` 或失败路径下的 `etl_error`；`ETL_EXTRACT_FAILED` / `ETL_VLM_TIMEOUT` 等仍由既有 envelope 表达。

### 测试证据（本地）

- `pytest tests/etl/test_qualification_bundle.py`：**14 passed**
- `pytest tests/etl`：**25 passed**

### 验收命令

```bash
python -m pytest tests/etl/test_qualification_bundle.py -q
python -m pytest tests/etl -q
```

---

**未覆盖其他 Feature；合并由 Integrator 负责。**
