# F-RSN-012 — 会话首条消息（全文复制）

你是 **Feature Unit**，**仅**负责 **`F-RSN-012`**，模块 **`reasoning`**。

## 硬约束

- 只在 **`src/specaudit/reasoning/**`、`tests/reasoning/**`** 内改动业务逻辑；**`workspace/contract_docs/**`** 仅当 **§3 DoD** 或产品策略要求 **扩展 `optional_context`** 字段/枚举时修改，且须与 **`optional_context_schema.json`** 一致、**无破坏性**（或经 Architect 签 **`decisions_log`**）。
- **必须保留**：**F-RSN-010**（`audit_depth`、`p0_gate` 阶段 1 跑满后短路）、**F-RSN-011**（`audit_structured_license` 收集式缺件）。本 Feature **只**处理 **`lic is None`** 路径下 **`hard_missing` 与包级缺类的可见性 / 默认策略**，**不**削弱执照子审核、**不**伪造 ETL 未抽取字段。
- 合并前 **`pytest tests/reasoning`**、**`ruff check`**（触及路径）通过。

## 规格真源（必读顺序）

1. **`workspace/docs/门禁缺件全景愿景-分期与Feature.md`** — §2 期 **1**、§3 **F-RSN-012 DoD**、**§2.5**（与 ETL Feature 的合并顺序）。
2. **`docs/api/by-feature/F-RSN-012.md`** — 对外说明与验收锚点。
3. 现状代码：**`src/specaudit/reasoning/bundle_rules.py`** — **`_p0_package_missing_items`**、**`audit_qualification_bundle`**（`hard_missing.extend(...)` 后 **`_primary_business_license` / `lic is None`** 分支）。

## 背景（实现与缺口）

- 代码上已 **先** `extend` 包级 **`MISSING_DOC_TYPE_*`**，**再**在 **`lic is None`** 时 **append** **`MISSING_BUSINESS_LICENSE`**。若产品仍见「史大腿类仅一条」，常见原因是 **`enable_package_coverage` 默认关** 或 **`coverage_profile` 非 `p0_screening`**，包级分支根本不产出缺类。
- 本 Feature 交付 = **§3 DoD 可验收** + **`decisions_log` D-xx** 钉死：**门禁 / 默认请求**下是否开启 coverage、是否与 **`audit_depth=p0_gate`** 组合表一并说明。

## 任务（模块级 WBS）

### W1 — 行为盘点与基线用例

- 列出 **`audit_qualification_bundle`** 在 **`lic is None`** 时写入的 **`hard_missing` 顺序与 codes**；对照 **`_p0_package_missing_items`** 的进入条件（`enable_package_coverage`、**`_coverage_profile(ctx) == "p0_screening"`**）。
- 新增 **`tests/reasoning/test_f_rsn_012.py`**：至少包含下表 **#S1、#S2**（可先红后绿）。

### W2 — 产品策略落地（代码 + 契约）

- 与产品/Architect 确认以下之一（**必须写入 `decisions_log`**）：
  - **A**：保持默认 **`enable_package_coverage=false`**，但 **文档与 OpenAPI** 明确「要见包级缺类须显式开」；**补充** 集成测或 E2E 说明；**或**
  - **B**：为 **`p0_gate` / 门禁 POV** 增加 **专用默认**（例如仅当 `audit_depth=p0_gate` 时隐式等价于开启包级 screening，**不**影响 `p1_full` 历史行为）— **须在 `optional_context_schema` + D-xx 写清**，避免静默改全网。
- 按选定策略改 **`bundle_rules`**（及必要时 **`_audit_depth` / optional_context 解析**），使 **§3 DoD** 在约定场景下 **稳定可测**。

### W3 — DoD 闭环

- **§3 勾选**：
  - **`lic is None`** 且 **`enable_package_coverage` + `p0_screening`**（或 D-xx 定义的等价条件）时，`hard_missing` **至少**含 **`MISSING_BUSINESS_LICENSE`** 与 **对当前包为真的** **`MISSING_DOC_TYPE_*`**；**顺序**与 **D-xx** 一致。
  - **`p0_gate`** 下不进入阶段 2 时，上述仍成立（与 F-RSN-010 一致）。

### W4 — 回归

- **`pytest tests/reasoning`** 全量；重点：**`test_f_rsn_010.py`**、**`test_f_rsn_011.py`**、**`test_f_rsn_003.py`**（coverage 相关若有）。

### W5 — 契约与对外描述

- 若改了 **`optional_context`** 行为或字段：**`workspace/contract_docs/optional_context_schema.json`** + **`docs/api/openapi.yaml`**（Integrator 可分批合并）。
- **`docs/api/by-feature/F-RSN-012.md`**：更新 Summary / Tests / Status，与实现一致。

### W6 — 留痕与登记

- **`workspace/decisions_log.md`**：追加 **`D-RSN-012`**（默认 coverage、门禁组合、`MISSING_*` 顺序）。
- **`features.json`** 标 **`done`**、**`topology_gate_evidence`**：由 Feature Unit 或 **Integrator** 按流程补齐。

## 验收矩阵（自动化最低线）

| ID | 场景 | 期望 |
|----|------|------|
| S1 | **`lic is None`** + **`enable_package_coverage=true`** + **`coverage_profile=p0_screening`** + 包内缺至少一类 P0 文档 | `hard_missing` **同时**含 **`MISSING_BUSINESS_LICENSE`** 与 **至少一条** **`MISSING_DOC_TYPE_*`**（对应该包） |
| S2 | 与 S1 相同 + **`audit_depth=p0_gate`** | 同 S1，且 **未**执行阶段 2 规则（可沿用 F-RSN-010 断言风格） |
| S3 | **`lic is None`** + coverage **关**（默认） | 行为符合 **D-xx**（仅 `MISSING_BUSINESS_LICENSE` **或** D-xx 定义的扩展行为），**不得**静默丢 **`MISSING_BUSINESS_LICENSE`** |

## 非目标（本期不做）

- **F-ETL-008 / F-ETL-009**（ETL 召回与错误多映射）。
- **阶段 2** 跨类型缺件「列全」（可选 **F-RSN-013**，见全景 §2 期4）。

## 依赖

- **F-RSN-010**、**F-RSN-003**、**F-RSN-011**（须在主干已 **done**）。

## 与通用 Prompt 的配合

1. **`docs/api/FEATURE_UNIT_PROMPT.md`** → Feature ID **`F-RSN-012`**
2. **`enterprise-ai-workflow-template/prompts/feature-unit.prompt.md`** → **`[MODULE_ID]`** = **`reasoning`**

## 文档清单

| 文档 | 动作 |
|------|------|
| `docs/api/by-feature/F-RSN-012.md` | 与实现对齐、补测试结果与 Status |
| `workspace/decisions_log.md` | **D-RSN-012** |
| `workspace/contract_docs/optional_context_schema.json` | 若策略 B 或字段扩展 |
| `docs/api/openapi.yaml` | 若有对外 optional_context 描述 |

---

## 交付报告（可复制给 Integrator）

- **Feature ID**: `F-RSN-012`
- **规格真源**: `workspace/docs/门禁缺件全景愿景-分期与Feature.md` §3
- **策略**: **B** — **`_p0_package_screening_active`**：`audit_depth=p0_gate` 时**不必**再设 `enable_package_coverage` 即做与 **`p0_screening`** 相同的 P0 缺类枚举；或保留 **`enable_package_coverage` + `coverage_profile=p0_screening`**。默认 **`p1_full`** 且无 coverage 时仍仅 **`MISSING_BUSINESS_LICENSE`**（#S3）
- **实现入口**: `bundle_rules.py` — **`_p0_package_screening_active`**、**`_p0_package_missing_items`**；**`hard_missing` 顺序**见 **D-RSN-012**（先 **`MISSING_DOC_TYPE_*`**，末 **`MISSING_BUSINESS_LICENSE`**）
- **decisions_log**: **D-RSN-012**
- **契约**: **`optional_context_schema.json`**（`audit_depth` / `coverage_profile` 描述对齐 D-RSN-012）
- **文档**: `docs/api/by-feature/F-RSN-012.md`
- **测试**（本地）: `pytest tests/reasoning` — **49 passed**（含 **`test_f_rsn_012.py`** #S1–#S3 与仅 `p0_gate` 隐式门禁）
- **Topology Gate**: `gate_decision=pass`，`run_id=a5bebf56-c42d-4bdb-b214-11a87d0d7ca6`，`reports/topology-gate-result.json` / `.sarif` / `metrics/`；**`by_feature_doc`**: `docs/api/by-feature/F-RSN-012.md`
