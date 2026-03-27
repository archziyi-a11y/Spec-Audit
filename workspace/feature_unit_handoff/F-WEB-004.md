# F-WEB-004 — 会话首条消息（全文复制）

你是 **Feature Unit**，**仅**负责 **`F-WEB-004`**，模块 **`web`**。

## 硬约束

- 只在 **web** `owned_paths` 内改动：`src/specaudit/web/**`、`tests/web/**`
- **zip 路径 hint** 主文件：`src/specaudit/web/zip_import.py`（`_guess_document_type_hint` 等）

## 任务

**味之轩迭代 M4（web 半扇）**：扩展/校正 **压缩包内相对路径 → `document_type_hint`** 的规则，使味之轩材料包目录与 **`workspace/data`** 约定一致，**降低** 进入 ETL 后 **`unknown`** 的比例。与 **F-ETL-007**（Route 层）互补；合并前对齐 **`qualification_submission`** 形状。

## 必读

1. `workspace/features.json` → **F-WEB-004**
2. `workspace/docs/味之轩ETL全链路验收与迭代计划.md` §4 M4
3. `src/specaudit/web/zip_import.py`

## 依赖

- 无。

## 与通用 Prompt 的配合

1. **`docs/api/FEATURE_UNIT_PROMPT.md`** → **`F-WEB-004`**
2. **`feature-unit.prompt.md`** → **`[MODULE_ID]`** = **`web`**

## 文档

- **`docs/api/by-feature/F-WEB-004.md`**

---

## 交付报告（可复制给 Integrator）

- **Feature ID**: `F-WEB-004`
- **改动文件**:
  - `src/specaudit/web/zip_import.py` — `_guess_document_type_hint` 扩展与税务优先级；`_should_ignore_path`；`unpack_zip_to_submission` 收集时过滤
  - `tests/web/test_zip_import.py` — 味之轩路径映射 + OS 元数据忽略
- **契约更新**: 无字段变更；仍符合 `qualification_submission.schema.json`
- **行为摘要**:
  - 味之轩典型目录/文件名 → 对应 `document_type_hint`
  - **`税收完税证明*.pdf`** 等优先 **`tax_payment_certificate`**
  - 忽略 `.DS_Store`、`Thumbs.db`、`desktop.ini`、`__MACOSX/**`
- **测试结果**（本地）:
  - `pytest tests/web/test_zip_import.py`：**2 passed**
  - `pytest tests/web`：**6 passed**
- **Topology Gate**:
  - **gate_decision**: `pass`
  - **policy_version**: `topology_assets_pack_20260316_163932`
  - **decision_reason**: module_delivery：clean_simple 拓扑门禁通过（warn-as-pass）；F-WEB-004 zip_import 路径 hint 与 tests/web 已验证
  - **run_id**: `71c1df7d-c82b-494d-8778-a728269f389f`
  - **artifacts**: `reports/topology-gate-result.json`、`reports/topology-gate.sarif`、`reports/metrics/topology-gate-metrics.json`
  - **by_feature_doc**: `docs/api/by-feature/F-WEB-004.md`
- **风险与后续建议**:
  - 新材料目录命名若超出当前词表，在 **`decisions_log`** 补 **D-WEB-00x** 或扩展 `_guess_document_type_hint` 并加测。
