# 规则保底 + LLM 增召回 — 全量实施计划

**版本**：2026-03-30  
**性质**：标准计划（**尽量全量完成**，非最小可用）；与现有契约、ETL/Reasoning 分层一致。  
**上位文档**：[门禁缺件全景愿景-分期与Feature.md](门禁缺件全景愿景-分期与Feature.md)、[《补全计划书》](补全计划书.md)、[`docs/api/VLM_INTEGRATION.zh-CN.md`](../../docs/api/VLM_INTEGRATION.zh-CN.md)  
**真源登记**：落地后须在 `workspace/features.json` 登记 Feature；裁决追加 `decisions_log.md`（**D-xx**）。

---

## 安全与密钥（必读）

- **禁止**在仓库、本文档、截图、CI 日志中写入 **API Key** 或「测试 key」明文。  
- 硅基流动与 MiniMax 等凭据**仅**通过环境变量或组织内密钥管理注入（如 `SILICONFLOW_API_KEY`）。  
- 若密钥曾在聊天、邮件等**非密管渠道**出现，须在**平台侧立即轮换**该 key，并视为已泄露处理。

**联调模型（文档化目标，非密钥）**

| 项 | 约定 |
|----|------|
| 推理/视觉平台 | **硅基流动**（OpenAI 兼容 `chat/completions`） |
| 测试用模型（示例） | **MiniMaxAI / MiniMax-M2.5**（或平台控制台展示的等价 **Pro** 档 vision 模型名；以硅基流动**实际可用模型 ID** 为准） |
| Base URL | 以硅基流动文档为准（常见为 `https://api.siliconflow.cn/v1`）；写入 **`SPECAUDIT_OPENAI_BASE_URL`** 或专用 **`SPECAUDIT_SILICONFLOW_BASE_URL`**（实现时二选一并在 `VLM_INTEGRATION` 中写清） |

---

## 1. 目标与范围（全量）

在**不推翻**「`extraction_record` 为 Reasoning 真源、规则定义硬边界」的前提下，系统性提升 **document_type 路由召回** 与 **关键字段抽取可用率**，并做到：

1. **可测**：分层黄金包 + 指标（类型路由准确率/召回、字段非空率、`unknown` 占比、每包外呼次数与成本）。  
2. **可控**：闸门、每包/每类调用**预算**、失败回退路径明确。  
3. **可审计**：`hint_provenance`、模型与提示版本可追溯（建议在 `warnings` 或内部 metadata 中可观测，不破坏现有 OpenAPI 对外字段则可写 `decisions_log` 约定）。  
4. **与门禁叙事对齐**：ETL 召回提升**单独验收**，不自动把「模型猜到了」等同「规则缺项消失」——与 [门禁缺件全景愿景](门禁缺件全景愿景-分期与Feature.md) 中 **C 层（ETL）** 与 **A/B/D（Reasoning/映射）** 分工一致。

---

## 2. 标准数据流（落地形态）

```text
QualificationSubmission（含可选 document_type_hint / source_hint）
    → zip 路径规则（zip_import）【规则，零模型】
    → Route：path_hint → 通用 OCR（可选）→ 视觉分类 merge（可选）→ no_hint_fallback
    → [全量增项] 多候选生成（规则+目录共现）→ 窄域重排/分类（模型，可选闸门）
    → Extract：执照云 OCR（若有）→ VLM 结构化（硅基 + MiniMax 等可配置）
    → extraction_record（契约真源）
    → Reasoning（bundle_rules / license_rules / 映射层）
```

**原则（与最佳实践一一对应）**

| 实践 | 本计划中的落地 |
|------|----------------|
| 规则保底 | `route_strategy` 顺序保持；`no_hint_fallback` 与路径规则持续迭代；Reasoning **不伪造**未抽取字段。 |
| LLM 只吃窄任务 | 分类器/VLM 仅做 **类型标签** 或 **已定类型下的 JSON 字段**；多候选阶段仅做 **从候选集合中选/排序**。 |
| 闸门 | 有可靠 `path_hint` 时默认 **fill_missing**；**override** 仅在高置信 + 产品开关；按包 **调用上限**。 |
| 校验 | 模型输出经 **枚举与路径校验**（已在 `visual_routing` / catalog 有部分基础）；全量计划扩展至多候选 JSON Schema + 校验器。 |

---

## 3. 分期总览与 Feature 映射

> 下列 **F-ETL-010 / F-ETL-011 / F-WEB-005** 为**本计划建议号**；若与仓库已占用 ID 冲突，以 Architect 在 `features.json` 分配为准，并改本文档交叉引用。

| 期 | 名称 | 全量目标摘要 | 建议 Feature | 依赖 |
|----|------|----------------|--------------|------|
| **M0** | 基线与指标 | 定义 **类型路由 / 字段召回** 分层评测集（味之轩、史大腿、汇通等黄金包 + 脱敏扩展包）；基线报表模板（JSON/Markdown）；**不写业务代码也可先跑**「仅规则」对照组 | **F-ETL-013**（`workspace/features.json` 已登记） | 现有 zip 与 inspect 流程；**先于 F-ETL-010** |
| **M1** | 硅基流动 + MiniMax 接线 | 统一 **OpenAI 兼容**客户端配置：Base URL、Key、Model 环境变量；**VLM** 与 **Classifier** 均可指向硅基流动；`docs/api/VLM_INTEGRATION.zh-CN.md` 增补「硅基流动」专节；**Stub 默认不变**；集成测试 **mock 优先** + 可选 `pytest -m siliconflow` 真机标记 | **F-ETL-010**（与 **M2** 同一 Feature 验收，见下） | F-ETL-002/003、**F-ETL-013**、`vlm_factory`/`classifier_factory` |
| **M2** | 闸门、预算与策略产品化 | `route_strategy.json` 扩展：**每包最大分类/VLM 次数**、按 `document_type` 分层预算；**override** 与 **fill_missing** 与 `optional_context` 或环境变量组合表写入 `decisions_log`；观测日志：`hint_provenance` + **model_id 摘要**（若合规） | **已并入 F-ETL-010**（**无 F-ETL-010b**） | F-ETL-007、visual_routing、**F-ETL-013** |
| **M3** | 多候选 + 窄域重排（全量） | Route 层显式 **候选列表**（路径片段、同目录邻文件、文件名关键词打分）；**LLM/分类器**仅输出 `document_type` ∈ `DOCUMENT_TYPE_IDS` 或 Top-K；**校验器**拒绝非法路径/类型；与 `merge_target_type_with_visual_route` **合成顺序**在 `decisions_log` 钉死 | **F-ETL-011** | F-ETL-010、catalog、F-ETL-007 |
| **M4** | 门禁与缺件叙事对齐 | 落实 [门禁缺件全景愿景](门禁缺件全景愿景-分期与Feature.md) 中 **F-RSN-012**、**F-ETL-008**、**F-ETL-009**（全量 DoD，非占位）：包级缺类合并、`valid_until` 召回、多原因 `hard_missing`/`details` | **F-RSN-012**、**F-ETL-008**、**F-ETL-009** | F-RSN-010、F-RSN-003 等（见愿景文） |
| **M5** | 云 OCR 与双阶段抽取 | `VLM_INTEGRATION` §7：**云 OCR 接线**（执照优先）+ 失败回退 VLM；减少「单模型端到端」幻觉与成本；全量：**各专项 extract_* 与缓存键策略** | 可拆 **F-ETL-012** 或并入 F-ETL-008 | cloud_ocr、bundle |
| **M6** | 减人工与编排 | **QualificationSubmission** 路径：`document_type_hint` / `source_hint` 由 Skill 或**人工补录 UI**注入（**F-WEB-005**）；可选：审核台「模型 Top-3 + 一键确认」仅影响**下一次提交**的 hint，不直接改 Reasoning 真源逻辑 | **F-WEB-005** | F-WEB-004、契约 schema |

**依赖顺序（建议 Integrator 合并）**：M0 → **M1（F-ETL-010）** → M2 → **M3（F-ETL-011）** → M4（与愿景并行可部分重叠）→ M5 → M6。

---

## 4. 各期 Definition of Done（全量）

### M0

- [ ] 至少 **N≥3** 个黄金包（含现有味之轩/史大腿/汇通类）的 **路由真值表**（路径/文件 → 期望 `document_type`）版本化存放（路径在 `workspace/data/` 或专用子模块，**不含密钥**）。  
- [ ] 指标脚本或文档化手工步骤：`unknown` 计数、误路由列表、`MISSING_*` 与 ETL 错误交叉对照。  
- [ ] 基线报告模板一次试跑归档（可为 CI artifact 设计说明）。

### M1 — F-ETL-010

- [ ] 环境变量：`SPECAUDIT_VLM_ENABLED` + **硅基流动** Base URL + Key（变量名文档化）；Classifier 可选用 **同一网关不同 model**（`SPECAUDIT_CLASSIFIER_*`）。  
- [ ] **MiniMax-M2.5**（或控制台等价 ID）在 README/VLM 文档中给出**示例**配置片段（**占位符**代替 key）。  
- [ ] 单测不依赖外网；可选 `@pytest.mark.siliconflow` 真机测试**默认跳过**。  
- [ ] `docs/api/by-feature/F-ETL-010.md` + `decisions_log` **D-xx**（供应商、模型、超时、降级策略）。

### M2（与 F-ETL-010 合并验收）

- [ ] 每包调用上限：超限则跳过模型步骤并打 `warnings`，行为在测试中覆盖。  
- [ ] `optional_context` 或 env **策略矩阵**（fill_missing / override）一页表 + D-xx。  
- [ ] **说明**：不再单独登记 **F-ETL-010b**；**F-ETL-010 标 done** 须 **§4 M1 + M2** 同时打勾。

### M3 — F-ETL-011

- [ ] 候选生成：**可配置**规则集 + 单元测试（含恶意/超长路径）。  
- [ ] 模型输出 JSON Schema + 校验；失败回退 **unknown** 或路径 hint。  
- [ ] 黄金包 **召回率相对 M0 基线**有文档化对比（不要求百分比承诺，要求**前后对照表**）。

### M4 — F-RSN-012 / F-ETL-008 / F-ETL-009

- [ ] 以 [门禁缺件全景愿景 §3](门禁缺件全景愿景-分期与Feature.md) DoD 为准，**全量打勾**。

### M5

- [ ] 执照分支：**云 OCR 优先**路径可走通；无 SDK 时文档说明 Stub 行为。  
- [ ] 缓存键包含 provider 与版本，避免混缓存。

### M6 — F-WEB-005

- [ ] 前端或 API：**可选**提交 `document_type_hint` 的通道与 OpenAPI 描述一致。  
- [ ] 安全：仅可信角色可写 hint（若走公开 API 则需鉴权，由产品定）。

---

## 5. 风险与缓解

| 风险 | 缓解 |
|------|------|
| 模型费用与限流 | M2 预算；缓存；大包异步队列（产品级，可选） |
| 幻觉导致错类型 | 校验器 + Reasoning 仍按 structured 判缺；override 默认关 |
| 与 Topology/CI 冲突 | 新 Feature 单独 PR，`features.json` 与 gate 矩阵更新 |
| 密钥泄露 | 本文 §安全；CI 用 secrets，禁止打印 env |

---

## 6. 状态与下一动作

| 项 | 值 |
|----|-----|
| 本文 | **活文档**；Feature 以 `workspace/features.json` 为准 |
| 已登记 | **F-ETL-013**（M0）、**F-ETL-010**（M1+M2）、**F-ETL-011**、**F-ETL-012**、**F-WEB-005**；门禁 M4 见 **F-RSN-012**、**F-ETL-008**、**F-ETL-009**；可选期4 **F-RSN-013**（P3，产品门控） |
| handoff | `F-ETL-013.md`、`F-ETL-010.md`、`F-ETL-011.md`、`F-ETL-012.md`、`F-WEB-005.md`；M4 与 **F-RSN-013** 见对应 handoff |
| 下一动作 | **先 F-ETL-013** → **F-ETL-010**（M1+M2）→ **F-ETL-011** → …（详见 **§8**） |

---

## 7. 与现有文档的交叉引用

| 文档 | 关系 |
|------|------|
| `门禁缺件全景愿景-分期与Feature.md` | 缺件「列全」与 ETL/RSN 分层；M4 对齐 |
| `docs/api/VLM_INTEGRATION.zh-CN.md` | M1/M5 必须同步更新 |
| `workspace/contract_docs/qualification_submission.schema.json` | M6 hint 契约 |
| `src/specaudit/etl/bundle.py`、`visual_routing.py`、`zip_import.py` | M1–M3 主改动面 |
| [`门禁缺件全景愿景-分期与Feature.md`](门禁缺件全景愿景-分期与Feature.md) **§2.5** | M4 与 M1～M6 的 **合并顺序**、F-ETL-012 与 F-ETL-008 **非硬串行** 说明 |

---

## 8. Feature 分组、阶段落地效果与顺序（诚实版）

下列分组按 **「合并后用户/集成可感知的效果」** 划分，而非仅按模块 ID。**目标**：全量计划 **§3～§4** 可逐项打勾，**减少返工**（尤其避免 **011 无 M0 基线**、**010 无 M2 预算** 就标 done）。

### 组 A — 可测基线（先落地）

| Feature | 阶段效果（验收后世界变成什么样） |
|---------|----------------------------------|
| **F-ETL-013** | 有 **版本化的路由真值表 + 基线报告模板 + 一次试跑记录**；后续任何 Route/模型改动都能回答「比基线好还是坏」。 |

**顺序**：**全链路第一条**（在 F-ETL-010 之前）。

### 组 B — 外呼可控 + 网关统一

| Feature | 阶段效果 |
|---------|----------|
| **F-ETL-010**（M1+M2） | 硅基流动等 **网关可配置**；**每包调用有上限**；**override/fill_missing 有策略矩阵**；**hint 与 model 可追溯**（warnings/日志）。无此组则 011/012 **成本与行为不可控**。 |

**顺序**：**F-ETL-013 → F-ETL-010**。

### 组 C — 路由「全量」能力

| Feature | 阶段效果 |
|---------|----------|
| **F-ETL-011** | **多候选 + 窄域重排**；对照明细表：**相对组 A 基线** 的 before/after（计划 §4 M3）。 |

**顺序**：**组 B 完成后**再合并（依赖 F-ETL-010；**显式依赖 F-ETL-013** 防止并行误序）。

### 组 D — 门禁缺件叙事（M4，可与 C 部分并行）

| Feature | 阶段效果 |
|---------|----------|
| **F-ETL-008** | 执照 **`valid_until`/路由** 在黄金包上 **可稳定进 structured**，减少「味之轩式」误报缺期限。 |
| **F-RSN-012** | **无执照**时 **包级缺类 + `MISSING_BUSINESS_LICENSE`** 在约定 coverage 下 **同时可见**；默认策略由 **D-xx** 钉死。 |
| **F-ETL-009** | **至少一种** ETL 失败路径 **多条 hard_missing 或结构化 details**；**非**「全 ETL 码一次改完」（余量须 **decisions_log 分期**）。 |

**顺序**：Integrator 建议 **在 F-ETL-011 主干上** 重跑 E2E（门禁全景 **§2.5**）；**F-ETL-009** 宜在 Route/Extract **形态稳定**后再大改映射。

### 组 E — 云 OCR 与双阶段（执照优先）

| Feature | 阶段效果 |
|---------|----------|
| **F-ETL-012** | **云 OCR 优先 + VLM 回退**；缓存键 **provider+版本**；**M5 本期 extract 专项范围** 由 **D-xx** 与 **F-ETL-008** 分工钉死，避免与 008 **重复实现**。 |

**顺序**：**F-ETL-010** 后；与 **F-ETL-008** **联调**（非 `features.json` 硬依赖，见 §2.5）。

### 组 F — 人工补标通道

| Feature | 阶段效果 |
|---------|----------|
| **F-WEB-005** | **API/OpenAPI + 契约** 与 per-file **hint** 一致；**「审核台 Top-3 + 一键确认」** 若不做须在 **by-feature + decisions_log 显式 defer**，避免与 §3 M6 **可选项**口径打架。 |

**顺序**：建议 **F-ETL-012** 与路由主干稳定后做，减少 hint 与路由 **来回改**。

### 组 G — 产品可选（不全做也**不**影响上述全量闭环）

| Feature | 说明 |
|---------|------|
| **F-RSN-013** | 门禁全景 **§2 期4**；**仅产品签后**做；否则保持 **todo** 或 **cancelled**（并入 012 时）。 |

### 返工风险提示（诚实）

1. **跳过 F-ETL-013** 就做 011：「相对 M0 对照表」**无真源**，易在 Integrator 阶段 **整表重做**。  
2. **F-ETL-010 只做 M1 不做 M2**：与计划 **§1 可控/可审计** 不一致，后续补预算 **可能推翻 Route 调用路径**。  
3. **F-ETL-012 与 F-ETL-008 边界不写 D-xx**：可能出现 **双份云 OCR** 或 **漏接**。  
4. **F-WEB-005 口头说不做 Top-3 但不 defer**：全量 §3 M6 **可选项** 状态不清。
