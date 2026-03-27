# F-ETL-003 — Route/Extract 两阶段、策略表、缓存与通用 OCR 路由

本文档只覆盖 **ETL 模块**中与 `F-ETL-003` 相关的外部可观测行为与示例；不更改契约语义（`qualification_bundle` / `extraction_record` 输出结构保持一致）。

## 目标行为（对外可观测）

1. **Route / Extract 两阶段**
   - Route 阶段：为每个 `qualification_submission.files[]` 解析出 `resolved_document_type`（或 `unknown`），并输出“路由告警 warnings”（供审计/调试）。
   - Extract 阶段：根据 `resolved_document_type` 进入对应抽取路径：
     - `business_license`：优先阿里云结构化 OCR（Recognize*）-> 失败再走 VLM 抽取
     - `id_card` / `property_rights`：优先阿里云结构化 OCR（Recognize*）-> 失败再走多文档 VLM（若可用）
     - 其他类型：按 VLM 多文档抽取；不可用时以 POV 占位 structured 返回

2. **弱化“无 hint 默认 business_license”**
   - 当单文件 `document_type_hint` 未提供/无效，且未能通过可选 Route 步骤（通用 OCR/视觉分类器）得到确定类型时：
     - `extraction_record.document_type` 将回退为 `unknown`
     - structured 为 POV 占位（包含 `stub=true`）

3. **通用 OCR 仅用于 Route hint**
   - Route 层的“阿里云通用 OCR”仅用于猜测/补强 `resolved_document_type`（hint 来源）。
   - Extract 层的结构化字段仍优先使用阿里云结构化 Recognize*（不得用通用 OCR 全文代替专项字段）。

## Route 策略表（占位，可配置）

实现内置了 Route 策略骨架（可通过环境变量覆盖 JSON）：

- 默认无 hint 回退：`unknown`
- 可选步骤顺序（占位）：`path_hint` -> `generic_ocr_hint_optional` -> `visual_classifier_hint_optional` -> `no_hint_fallback`

若通用 OCR/视觉分类器在当前运行环境未启用或 SDK 不可用，则步骤会跳过并在 `warnings` 中记录 `*_skipped` / `*_no_text` 等信息（不阻断主路径）。

## 缓存层（进程内，避免重复云调用）

Route/Extract 都引入了进程内缓存，避免对同一 `payload` 重复调用云 OCR。

- 缓存 key：`sha256(payload) + stage`
- stage 命名（当前实现）：
  - `route_generic_ocr_text`
  - `structured_ocr_business_license`
  - `structured_ocr:{document_type}`（用于 `id_card` / `property_rights`）

缓存为 POV 运行时进程内状态；不会改动对外契约字段。

## warnings 可观测信号（用于前端展示/调试）

Route/Extract 可能产生（或透传）如下告警字符串片段：

- `route_no_hint_fallback`：无 hint 回退触发（当前回退到 `unknown`）
- `generic_ocr_cache_hit`：通用 OCR 命中缓存
- `route_hint:generic_ocr:business_license` / `:id_card` / `:property_rights`：通用 OCR 关键词命中并给出 hint
- `visual_route_fallback_unknown`：视觉分类器低置信时回退到 `unknown`
- `primary_extractor:aliyun_ocr`：Extract 使用了阿里云结构化 Recognize* 成功

前端若需要展示“为什么是 unknown”，可优先展示 `warnings` 中包含 `route_*` 的项。

## 示例：无 hint 回退到 unknown

当单文件没有 `document_type_hint`，且通用 OCR/视觉分类器均无法给出确定类型时，典型输出为：

```json
{
  "file_id": "file_123",
  "document_type": "unknown",
  "structured": {
    "extraction_confidence": 0.1,
    "stub": true,
    "pov_note": "document_type=unknown: specialized JSON schema not implemented in POV; placeholder for Reasoning wiring."
  },
  "warnings": ["route_no_hint_fallback"]
}
```

## 与其他 Feature 的边界

- 本 Feature 不实现包级 coverage/短路（`F-RSN-003`）。
- 本 Feature 不实现财报 xlsx 专用解析（`F-ETL-004`）。

