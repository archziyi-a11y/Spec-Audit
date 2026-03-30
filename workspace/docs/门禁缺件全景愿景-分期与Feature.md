# 门禁缺件全景愿景 — 分期与 Feature 映射

**版本**：2026-03-27  
**愿景（一句话）**：在 **`p0_gate` / 阶段 1** 语义下，**尽可能列全**与「缺件」相关的 **`hard_missing`**，且与 **ETL 产出形状**、**阶段 1/2 边界**一致；**不因单点早退**掩盖其它已可判定的缺项（含包级缺类）；**不**把「低召回」自动变成「多条款」，但**把「规则已检查的缺项」全部列出**。

**上位文档**：[《补全计划书》§1](补全计划书.md)、[`P0门禁与规则分阶段实施计划.md`](P0门禁与规则分阶段实施计划.md)、[`门禁缺件完整列表实施计划.md`](门禁缺件完整列表实施计划.md)

**真源登记**：`workspace/features.json`（一事一 Feature）；`workspace/decisions_log.md`（裁决追加 **D-xx**）

**规则保底 + LLM 增召回（全量实施计划，含 M0 基线、硅基流动/MiniMax 接线+M2 预算、多候选路由、云 OCR、hint UI）**：[`workspace/docs/规则保底与LLM增召回-全量实施计划.md`](规则保底与LLM增召回-全量实施计划.md) — Feature **`F-ETL-013`（M0）**、**`F-ETL-010`（M1+M2）**、**`F-ETL-011`～`F-ETL-012`**、**`F-WEB-005`**；**§8** 为分组与顺序真源。可选期4：**`F-RSN-013`**（`features.json` P3）。

---

## 1. 分层模型（避免「愿景」与「一期」混谈）

| 层 | 谁负责 | 典型产物 |
|----|--------|----------|
| **A. Reasoning 编排** | `bundle_rules.audit_qualification_bundle` | 何时合并 `MISSING_BUSINESS_LICENSE`、包级 `_p0_package_missing_items`、`audit_structured_license` 子结果；**不**伪造 ETL 未抽取的字段 |
| **B. 执照子审核（有执照对象）** | `license_rules.audit_structured_license` | 多字段 `MISSING_*` 收集式（**F-RSN-011**） |
| **C. ETL 抽取** | `specaudit.etl/**` | `document_type`、**`structured` 含 `valid_until` 等**；无则 Reasoning 只能报缺件/缺类 |
| **D. ETL→HTTP 错误映射** | `etl_error_mapping.map_etl_error_to_audit_result` | 单条/多条 `hard_missing` 与 `details` |

**原则**：**「列全」= 在 A+B+D 已定义的检查上列全**；**C 的召回** 不自动等价于「多条款」，需 **单独 ETL Feature** 提升字段/类型存在性。

---

## 2. 分期总览（全量完成愿景所需）

| 期 | 名称 | 目标摘要 | 建议 Feature ID | 依赖 | 状态 |
|----|------|----------|-----------------|------|------|
| **0** | 阶段边界与执照内多缺项 | `audit_depth` + 阶段 1 跑满；执照内 **USCC + valid_until** 等同次列全 | **F-RSN-010**、**F-RSN-011** | F-RSN-003（coverage 语义） | **已交付 / 已立项**（见 `features.json`） |
| **1** | 门禁编排：无执照时仍「多类缺」可见 | **无 `business_license` extraction** 时，不只一条 `MISSING_BUSINESS_LICENSE`：与 **包级缺类**（`_p0_package_missing_items`）**合并输出**；明确 **optional_context**（`enable_package_coverage`、`coverage_profile`）与 **默认门禁** 的组合行为 | **F-RSN-012** | F-RSN-010、F-RSN-003 | **待立项**（handoff 待建） |
| **2** | ETL：执照字段与存在性召回 | **`valid_until`/营业期限** 稳定进 `structured`；**路径含执照** 时提高 **`business_license`** 命中（与 F-ETL-006/007/005 迭代） | **F-ETL-008**（建议：执照期限与路由专项） | F-ETL-005、F-ETL-006、F-ETL-007 | **待立项** |
| **3** | ETL：错误映射多条 | `map_etl_error_to_audit_result` 支持 **多原因** 或 **结构化 `details`**，避免「仅一条 ILLEGIBLE_SCAN」与全景叙事冲突 | **F-ETL-009** | F-ETL-002 错误契约 | **待立项** |
| **4**（可选） | 阶段 2 不跑满时的「缺类」提示 | 仅在产品明确要求 **不跑阶段 2** 时仍列出 **跨类型** 缺项：用 **coverage** 或 **轻量枚举**，**不**复制阶段 2 全规则 | **F-RSN-013**（已登记 P3）或并入 **F-RSN-012** | F-RSN-010、契约 | **可选 / 待产品签** |

**说明**：

- **期 1（F-RSN-012）** 解决 **「史大腿」只报一条** 的 **编排**问题：在 **材料包层面** 可判定多类缺失时，**与** `MISSING_BUSINESS_LICENSE` **同时**出现在 `hard_missing`（需 `enable_package_coverage` 等开关或改默认策略，**须 decisions_log**）。
- **期 2（F-ETL-008）** 解决 **「味之轩」MISSING_VALID_UNTIL** 的 **召回**问题：同一愿景下 **ETL 与 RSN 分号**。
- **期 3（F-ETL-009）** 解决 **ETL 失败路径** 的「列表完整性」叙事。

编号 **F-RSN-012 / F-ETL-008 / F-ETL-009** 为 **建议号**；落地前在 `workspace/features.json` **登记**并建 **`workspace/feature_unit_handoff/F-XXX.md`**。

### 2.5 审阅：与《规则保底与LLM增召回》的衔接与合并顺序

**结论（是否改 F-RSN-012 / F-ETL-008 / F-ETL-009 的目标或拆号）**：**不必改**三者的 **职责边界与 DoD**；它们对应全量计划中 **M4**，与 **M1～M3、M5～M6**（**F-ETL-010～012**、**F-WEB-005**）是 **正交叠代**：M1～M3 提升 **路由与网关**，M4 落实 **缺件列全 + 执照字段 + 错误多映射**，M5 强化 **云 OCR 与回退**，M6 补 **hint 通道**。

**建议调整的是「实现/合并顺序」，而非 Feature 号**（与全量计划 §3 依赖顺序一致）：

| 建议序 | Feature | 说明 |
|--------|---------|------|
| 1 | **F-ETL-010** | 网关可配置；后续分类/VLM 才有稳定外呼前提 |
| 2 | **F-ETL-011** | 多候选 + 窄域重排；**先**稳定 `document_type`，再验 **F-ETL-008**（执照命中）与 **F-RSN-012**（多 `hard_missing`）更有意义 |
| 3（可部分并行） | **F-ETL-008**、**F-RSN-012** | ETL 字段召回与 Reasoning 编排可 **分 PR**；Integrator **验收 M4** 时建议 **在 F-ETL-011 已合并的主干上**重跑黄金包 |
| 4 | **F-ETL-009** | 错误映射多条；依赖链少，但宜在 **主要 Route/Extract 形态稳定**后再大改映射表 |
| 5 | **F-ETL-012** | 云 OCR 优先 + VLM 回退；**依赖 F-ETL-010**（与 M5 一致）；与 **F-ETL-008** **协同联调**，**不必**在 `features.json` 里把 012 **硬依赖** 008，以免阻塞 M5 与 M4 并行 |
| 6 | **F-WEB-005** | per-file hint / 人工补标；契约见 **`contract_docs/qualification_submission.schema.json`**、**`docs/api/openapi.yaml`** |

**F-RSN-012** 的 `depends_on_features` **可保持**以 Reasoning 为主（F-RSN-010 / 003 / 011）；**不强制**增加 **F-ETL-011**，避免编排 Feature 被 ETL 闸门阻塞——**验收顺序**上仍建议 **先 011 再重跑 012 的 E2E**。

---

## 3. 每 Feature 最小 DoD（验收锚点）

### F-RSN-012（门禁编排）

- [ ] `lic is None` 且 **`enable_package_coverage` + `p0_screening`** 时，`hard_missing` **至少**包含 `MISSING_BUSINESS_LICENSE` **与** 各 `MISSING_DOC_TYPE_*`（对当前包为真的项），顺序与 `decisions_log` 一致。
- [ ] `p0_gate` 下**不**进入阶段 2 时，上述行为仍成立（与 F-RSN-010 一致）。
- [ ] `docs/api/by-feature/F-RSN-012.md` + **D**-xx 在 `decisions_log.md`。

### F-ETL-008（执照期限/路由召回）

- [ ] 味之轩（或约定黄金包）在 **inspect** 与 **POST `/v1/audit/qualifications`** 下，`business_license.structured.valid_until` **非空** 或 **明确长期/无固定期限** 语义（与 `license_rules` 解析一致）。
- [ ] 与 **F-ETL-006** 文档关系写清（扩展 vs 替代）。

### F-ETL-009（ETL 错误多映射）

- [ ] 至少一种 ETL 码路径下 **`hard_missing.length > 1`** 或 **可文档化的 `details` 列表**；OpenAPI 描述无歧义。

---

## 4. 与现有文档的关系

| 文档 | 更新方式 |
|------|----------|
| [`门禁缺件完整列表实施计划.md`](门禁缺件完整列表实施计划.md) | **F-RSN-011** 对应「执照 POV 收集式」；全景 **分期** 以 **本文** 为准 |
| [`补全计划书.md`](补全计划书.md) | 引用本文作为 **P0 门禁缺件叙事** 的 **分期真源** |
| `workspace/features.json` | 新 Feature **登记**后，`architect_step5_trigger_matrix.module_tier.feature_ids` 补入新 ID |

---

## 5. 风险与阻塞

| 风险 | 缓解 |
|------|------|
| `enable_package_coverage` 默认关闭导致「仍只有一条」 | 产品定 **默认策略**；或 F-RSN-012 定义 **门禁专用** 开关 |
| 多条款导致 UI 噪声 | 运营摘要 **计数 + 折叠**；前端已有列表 |
| ETL 与 Reasoning 双改同一结论 | **分 Feature**、**分 PR**；Integrator 合并顺序：`F-ETL-008` → 再验 `F-RSN-*` |

---

## 6. 状态

| 项 | 值 |
|----|-----|
| 本文 | **活文档**；Feature 登记后以 `features.json` 为准 |
| 下一动作 | **F-RSN-012** handoff 已就绪 → Agent；并行产品签 **coverage 默认策略**；期4 见 **F-RSN-013** |
