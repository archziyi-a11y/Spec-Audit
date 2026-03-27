# F-ETL-007 — 味之轩 M4（ETL）：Route 降低 unknown

## Summary

在 **`bundle.py` Route 阶段**（`route_strategy`、通用 OCR hint、无 hint 回退）降低 **`document_type=unknown`**，与 **F-WEB-004**（zip 路径）互补。

## Contract

- `qualification_submission` / `extraction_record` 相关契约不变语义；若扩展枚举记 `decisions_log`。

## Test Plan

- `pytest tests/etl/test_qualification_bundle.py`（Route / 通用 OCR / 视觉路由衔接回归）
- `pytest tests/etl/**`

## 交付记录（测试轮 · M4）

**真源**：`workspace/docs/味之轩ETL全链路验收与迭代计划.md` §4 **M4**（ETL 侧 Route）。

本轮 **仅** 增补 `tests/etl/**`（`test_qualification_bundle.py`），覆盖：

| 用例 | 关注点 |
|------|--------|
| `test_route_generic_ocr_keywords_fill_missing_hint` | 无 path hint 时，通用 OCR 命中关键词 → `_route_one_file` 路由到 `business_license` |
| `test_route_generic_ocr_no_match_keeps_unknown_fallback` | 无匹配 → `no_hint_fallback=unknown`，并保留可观测 `warnings` |
| `test_visual_route_merges_when_no_path_hint` | 视觉路由与 route 阶段衔接，无 hint 时可补类型（示例 `tax_return`） |

**验收口径**：DoD「unknown 计数下降或可解释保留项」在本轮以 **单元回归** 固化（关键词命中降 unknown、无匹配显式 unknown + warnings、视觉合并补类型）；全 zip 级 unknown 统计与 **F-WEB-004** 互补。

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
