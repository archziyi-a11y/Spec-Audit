# F-RSN-012 — 门禁缺件全景·编排（无执照时合并包级缺类）

## Summary

在 **Reasoning A 层**（`bundle_rules.audit_qualification_bundle`）落实 **`workspace/docs/门禁缺件全景愿景-分期与Feature.md` §3**：当 **`business_license` 无法从 `extractions` 解析**（`lic is None`）时，响应中的 **`hard_missing` 须同时体现**：

1. 包级缺类（`_p0_package_missing_items` 产出的 **`MISSING_DOC_TYPE_*`**，在对当前包为真时）；  
2. **`MISSING_BUSINESS_LICENSE`**（材料包缺少可解析的执照抽取结果）。

**策略（D-RSN-012 = B）**：**`audit_depth=p0_gate`** 时隐式启用与 **`coverage_profile=p0_screening`** 相同的包级 P0 缺类枚举（`_p0_package_screening_active`），**无需**显式 `enable_package_coverage`；默认 **`p1_full`** 下仍须 **`enable_package_coverage` + `p0_screening`** 才产出 `MISSING_DOC_TYPE_*`，避免静默改变金标准全量路径。

**顺序**：先 **`extend`** 包级 `MISSING_DOC_TYPE_*`（`P0_REQUIRED_DOC_TYPES` 迭代顺序），再在 **`lic is None`** 时 **`append`** `MISSING_BUSINESS_LICENSE`（恒为列表末项）。

**与 F-RSN-010**：`audit_depth=p0_gate` 时阶段 1 跑满后返回，**不进入阶段 2**；本 Feature 的合并行为在 **`p0_gate` 与 `p1_full` 下均须成立**（与 F-RSN-010 一致）。

**真源**：`workspace/docs/门禁缺件全景愿景-分期与Feature.md` §2 期1、§3、**§2.5**（与 F-ETL-010～012 的 Integrator 合并顺序）。  
**Handoff**：`workspace/feature_unit_handoff/F-RSN-012.md`

## Contract

- `workspace/contract_docs/optional_context_schema.json`：`enable_package_coverage`、`coverage_profile`（及与 F-RSN-010 兼容的旧字段组合）。  
- `workspace/contract_docs/audit_result_schema.json`：`hard_missing[]` 中 `code` / `message` / `details` 形态；**不得伪造** ETL 未产出的业务字段。

## Code anchors（实现入口）

- `src/specaudit/reasoning/bundle_rules.py`
  - `_p0_package_missing_items`：包级 `MISSING_DOC_TYPE_*` 与 `present` / `required_any_of` 的 `details`。  
  - `audit_qualification_bundle`：约 L681–L716 — `hard_missing.extend(_p0_package_missing_items(...))` 后 `_primary_business_license` / `lic is None` 分支。

## 前端 / 运营展示要点

- `hard_missing` 为列表：UI 宜 **计数 + 可折叠列表**；`MISSING_BUSINESS_LICENSE` 与各类 `MISSING_DOC_TYPE_*` 可能同屏出现，**语义并列**（一类为「无执照对象」，一类为「包级套系缺类」）。  
- 若产品调整 **默认是否开启** `enable_package_coverage`，须在 **`decisions_log`** 留痕，避免与历史验收口径冲突。

## Tests（验收）

- `tests/reasoning/test_f_rsn_012.py`：#S1（显式 coverage + p0_screening）、#S2（+ `audit_depth=p0_gate`，阶段 2 不跑）、#S3（默认仅 `MISSING_BUSINESS_LICENSE`）、隐式门禁（仅 `p0_gate` 无 `enable_package_coverage`）。

## Status

**done** — 实现：`bundle_rules._p0_package_screening_active`；裁决：**`workspace/decisions_log.md` D-RSN-012**。Topology Gate 证据见 `workspace/features.json` **F-RSN-012**。
