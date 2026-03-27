# F-ETL-005 — 味之轩 M1：VLM 输入图像上限策略

## Summary

在 **多模态 API**（如方舟）单图 **字节/边长限制** 下，于 **ETL** 内对 **入 VLM 前的栅格 PNG** 做可配置降采样/压缩，避免 `OversizeImage`；与 **阿里云专项 OCR** 主路径解耦（执照优先云）。

## Contract

- 环境变量与行为见 `decisions_log` 或本文件；`error_codes` 不因本项新增静默 pass。

## Test Plan

- `pytest tests/etl/**`；味之轩 zip `inspect` 对照。

## 交付记录（实现轮）

**真源**：`workspace/docs/味之轩ETL全链路验收与迭代计划.md` §4 **M1**。

### 实现要点

- **`prepare_image_for_multimodal(raster_png)`**（`src/specaudit/etl/media.py`）：在送入多模态接口前做 **缩边（最长边）** + **按质量阶梯转 JPEG**，直至字节数低于上限或尽力而为；失败时 **回退原图**，不阻断主流程。
- **接入点**：`extract_license.py`（执照 VLM）、`bundle.py`（通用文档 `extract_document_structured`）、`visual_routing.py`（视觉分类前）；统一 **动态 `mime`**（`image/png` 或 `image/jpeg`）。
- **可观测性**：策略产生的告警以 **`mm_*`** 前缀写入 **`warnings`**（含 `mm_resized:`、`mm_transcoded_jpeg:`、`mm_policy_fallback_original` 等）。

### 环境变量（默认值）

| 变量 | 默认 | 说明 |
|------|------|------|
| `SPECAUDIT_MM_IMAGE_POLICY_ENABLED` | `true` | 关闭则直接透传原 PNG |
| `SPECAUDIT_MM_MAX_EDGE` | `2048` | 最长边像素上限；`0` 表示不缩边 |
| `SPECAUDIT_MM_MAX_BYTES` | `9500000` | 目标最大字节；`0` 表示不限制 |
| `SPECAUDIT_MM_JPEG_QUALITY_START` | `90` | JPEG 质量起点 |
| `SPECAUDIT_MM_JPEG_QUALITY_MIN` | `50` | JPEG 质量下限 |
| `SPECAUDIT_MM_JPEG_QUALITY_STEP` | `10` | 质量递减步长 |

### 测试证据（本地）

- `pytest tests/etl/test_qualification_bundle.py`：**14 passed**（含大图 / `mm_*` 可观测性）。
- `pytest tests/etl`：**25 passed**。
- `ruff check src/specaudit/etl tests/etl`；`mypy src/specaudit/etl`：**通过**。

---

**未覆盖其他 Feature；合并由 Integrator 负责。**
