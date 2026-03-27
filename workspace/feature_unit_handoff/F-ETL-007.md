# F-ETL-007 — 会话首条消息（全文复制）

你是 **Feature Unit**，**仅**负责 **`F-ETL-007`**，模块 **`etl`**。

## 硬约束

- 只在 **etl** `owned_paths` 内改动：`src/specaudit/etl/**`、`tests/etl/**`
- **不要**改 `src/specaudit/web/zip_import.py`（属 **F-WEB-004**）

## 任务

**味之轩迭代 M4（ETL 半扇）**：在 **`bundle.py` Route 阶段** 降低 `unknown`——`route_strategy`、`no_hint_fallback`、`_route_one_file` 内 **通用 OCR 后关键词启发**、与 **视觉路由** 的衔接等。真源：**`workspace/docs/味之轩ETL全链路验收与迭代计划.md`** §4 M4、§3 标签 **R-Route**。

## 必读

1. `workspace/features.json` → **F-ETL-007** 与 **F-WEB-004**（分工）
2. `src/specaudit/etl/bundle.py`、`route_strategy.py`

## 依赖

- 无；与 **F-ETL-006**、**F-WEB-004** 并行时协调 **`bundle.py`** 合并。

## 与通用 Prompt 的配合

1. **`docs/api/FEATURE_UNIT_PROMPT.md`** → **`F-ETL-007`**
2. **`feature-unit.prompt.md`** → **`[MODULE_ID]`** = **`etl`**

## 文档

- **`docs/api/by-feature/F-ETL-007.md`**

---

## 交付报告（可复制给 Integrator）

- **Feature ID**: `F-ETL-007`
- **改动范围**: 本轮 **仅** `tests/etl/**`（`test_qualification_bundle.py` 新增 3 组 M4 Route 回归）
- **覆盖点**:
  - `test_route_generic_ocr_keywords_fill_missing_hint` — 通用 OCR 关键词 → 无 hint 文件路由到 `business_license`
  - `test_route_generic_ocr_no_match_keeps_unknown_fallback` — 无关键词 → `unknown` + 可观测 `warnings`
  - `test_visual_route_merges_when_no_path_hint` — 视觉路由与 route 衔接，无 path hint 时补类型（示例 `tax_return`）
- **契约更新**: 无
- **测试结果**（本地）:
  - `pytest tests/etl/test_qualification_bundle.py`：**14 passed**
  - `pytest tests/etl`：**25 passed**
  - `ruff check tests/etl/test_qualification_bundle.py`：**通过**
- **Topology Gate**:
  - **gate_decision**: `pass`
  - **policy_version**: `topology_assets_pack_20260316_163932`
  - **decision_reason**: module_delivery：clean_simple 拓扑门禁通过（warn-as-pass）；F-ETL-007 M4 Route 回归测试与 tests/etl 已验证
  - **run_id**: `51f6f6c6-d89a-4555-a11a-7546a13c7e7a`
  - **artifacts**: `reports/topology-gate-result.json`、`reports/topology-gate.sarif`、`reports/metrics/topology-gate-metrics.json`
  - **by_feature_doc**: `docs/api/by-feature/F-ETL-007.md`
- **风险与后续建议**:
  - 若需 **味之轩目录形态** 下「多文件、混合 hint、unknown 计数」的集成级断言，可在 **`bundle.py` 路由阶段** 增加参数化测试或 zip 级验收（与 **F-WEB-004** 分工对齐）；非本轮 DoD 阻塞项。
