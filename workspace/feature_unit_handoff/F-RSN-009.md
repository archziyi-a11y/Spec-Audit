# F-RSN-009 — 会话首条消息（全文复制）

你是 **Feature Unit**，**仅**负责 **`F-RSN-009`**，模块 **`reasoning`**。

## 硬约束

- 只在 **reasoning** `owned_paths` 内改动：`src/specaudit/reasoning/**`、`tests/reasoning/**`
- 契约同步见 `features.json`；若需改 **`qualification_bundle` 合并语义** 须与 **ETL** 协调并 **追加 D-xx**

## 任务

**味之轩迭代 M3**：在 **两张 `id_card` 各含一面** 等真实材料形态下，使 **`PLAN-3.2.1-1.1` / `PLAN-3.2-G1`** 可验收——**在 `bundle_rules` 中**实现「同人两套 extraction 互为补全」**或** 在 **`decisions_log`** 钉死例外策略（须与 **D-RSN-004-003** 一致）。**禁止**静默削弱味之轩金标准 P1 语义（见《补全计划书》）。

## 必读

1. `workspace/features.json` → **F-RSN-009**
2. **`workspace/docs/味之轩ETL全链路验收与迭代计划.md`** §4 M3
3. **`decisions_log.md`** **D-RSN-004-003**、**F-RSN-005** handoff
4. `bundle_rules.py` 中 `_check_id_cards`

## 依赖

- **F-RSN-004**、**F-RSN-005** done。

## 与通用 Prompt 的配合

1. **`docs/api/FEATURE_UNIT_PROMPT.md`** → **`F-RSN-009`**
2. **`feature-unit.prompt.md`** → **`[MODULE_ID]`** = **`reasoning`**

## 文档

- **`docs/api/by-feature/F-RSN-009.md`**

---

## 交付报告（可复制给 Integrator）

- **Feature ID**: `F-RSN-009`
- **改动文件**:
  - `src/specaudit/reasoning/bundle_rules.py` — `_check_id_cards`：按同人聚合 `has_front`/`has_back`；保留 **D-RSN-004-003** 显式 role 时的角色完整性校验
  - `tests/reasoning/test_f_rsn_009.py` — 同人两条各一面 `pass`；不同人各一面 `fail` + **`PLAN-3.2.1-1.1`**
- **契约更新**: 无 schema 变更
- **测试结果**（本地）:
  - `pytest tests/reasoning/test_f_rsn_009.py tests/reasoning/test_f_rsn_005.py`：**5 passed**
  - `pytest tests/reasoning`：**36 passed**
- **Topology Gate**:
  - **gate_decision**: `pass`
  - **policy_version**: `topology_assets_pack_20260316_163932`
  - **decision_reason**: module_delivery：clean_simple 拓扑门禁通过（warn-as-pass）；F-RSN-009 身份证同人聚合与 tests/reasoning 已验证
  - **run_id**: `e114ba0b-53bb-4e8f-8b72-33ddec9b4c2a`
  - **artifacts**: `reports/topology-gate-result.json`、`reports/topology-gate.sarif`、`reports/metrics/topology-gate-metrics.json`
  - **by_feature_doc**: `docs/api/by-feature/F-RSN-009.md`
- **风险与后续建议**:
  - 若 ETL 侧合并/拆条 `id_card` 形状变化，保持 **`id_number`/`holder_name`** 可比对即可延续本策略。
