# 味之轩材料包：ETL 全链路验收与迭代计划

**版本**：2026-03-27  
**上位文档**：[`补全计划书.md`](补全计划书.md)（阶段 B/C、味之轩金标准）、[`计划书.md`](计划书.md)  
**关联代码**：`src/specaudit/etl/bundle.py`（Route + Extract）、`src/specaudit/web/zip_import.py`（zip→submission）、`scripts/inspect_bundle_from_zip.py`、`scripts/serve_web.py`

---

## 1. 文档目的

将「大图限制、路由 unknown、执照/身份证口径」等**务实策略**固化为**可分工、可验收**的迭代计划；与《补全计划书》中 **味之轩稳定通过** 目标对齐，**不替代**业务条文与 `rule_catalog`。

---

## 2. 测了什么、没测什么（避免误解）

| 路径 | 内容 | 说明 |
|------|------|------|
| **`python scripts/inspect_bundle_from_zip.py <zip>`** | **完整 ETL**：`unpack_zip_to_submission` → `extract_qualification_bundle` | 与 HTTP `POST /v1/audit/qualifications` 中 **解压后的 ETL 段相同**；包含 **魔数嗅探、路径 hint、通用 OCR 补 hint、可选视觉分类、无 hint 回退、按类型抽取（云 OCR / xlsx / VLM）**。**不是**「只测 VLM」。 |
| **浏览器 / `serve_web` + 前端** | **ETL + Reasoning** → `audit_result` | 多一层 **编排与规则**；用于验收 **FAIL 原因与 bundle 字段**是否一致。 |

结论：**路由是否给到 `document_type`**，应以 **inspect 输出**为准；若与浏览器结果不一致，先查 **是否同一 zip、同一 `env`（`env.aliyun` / `env.volcengine`）、是否重启进程**。

---

## 3. 问题分类（排障时先贴标签）

对每条 `extraction`（或每个源文件），在迭代表里打一类主因（可多选）：

| 标签 | 含义 | 典型现象 | 工程方向（摘要） |
|------|------|----------|------------------|
| **R-Route** | Route 未稳定到业务类型 | `document_type=unknown` + stub；或应为某类却成 unknown | `zip_import` 路径关键词、`document_type_hint`、`_route_one_file` 与 `route_strategy` |
| **E-Extract** | 类型对但结构化失败 | `etl_error`、`stub`、VLM 拒识、**图片 >10MB** | 栅格/压缩策略、`extract_*`、云 OCR 优先顺序、`document_prompts` |
| **M-Merge** | 业务上应多图合一 | 身份证 **两文件各一面**、规则要「同人一套」 | 材料包约定 **或** ETL 后处理合并进一条 `structured`（须与 **D-RSN-004-003** / Reasoning 对齐） |
| **V-Verdict** | ETL 已产出字段，规则仍 FAIL | `rule_violations` 与 `structured` 字段不匹配 | Reasoning / `bundle_rules`、**非**先换模型 |

---

## 4. 迭代里程碑（建议顺序）

### M1 — 入 VLM 前「可执行」的图像策略

- **目标**：消除 **方舟等多模态接口**对单图 **尺寸/字节上限**（如 10MB）导致的 `InvalidParameter.OversizeImage`。
- **手段**：在 **`rasterize_for_vlm` 之后或统一封装层** 做可配置降采样/压缩（环境变量：最大边长、最大字节、JPEG 质量）；**执照**仍以 **阿里云 Recognize*** 优先，避免无谓大图进 VLM。
- **验收**：同一份味之轩 zip，`inspect` 中不再出现因 **单图过大** 导致的 VLM 400；或明确降级为 `etl_error` 且可观测。

### M2 — 执照稳定 `business_license`

- **目标**：`qualification_bundle` 中至少 **一条**通过校验的执照 `structured`，且与材料一致（非 POV 占位）。
- **手段**：云 OCR 成功路径优先；失败再 VLM 且输入已符合 M1；校验失败时 **可观测** `ETL_EXTRACT_FAILED` 原因。
- **验收**：`inspect` / HTTP 下 **`document_type` 计数含 `business_license`**，且 **非**纯 stub（或仅允许文档化的演示例外）。

### M3 — 身份证「正反面 + 角色」与材料包约定

- **目标**：满足 **PLAN-3.2.1-1.1 / G1** 可执行口径（见 **F-RSN-005** 与 `decisions_log`）。
- **手段**：**二选一或组合**——（a）zip 目录/命名约定使同人正反落在可合并逻辑；（b）ETL 输出层合并 `has_front`/`has_back`/`holder_role`；（c）在规则中接受「两张 id_card 互为补全」若已在 **D-xx** 钉死。
- **验收**：Reasoning 对味之轩 **不再**仅因「未同时识别正反面」误杀（在材料真实齐全前提下）。

### M4 — 降低 `unknown` 占比

- **目标**：与 `zip_import._guess_document_type_hint`、Route 策略一致，使 **应归类** 的文件进入正确 `document_type`。
- **手段**：核对 **`workspace/data/味之轩材料`** 相对路径与关键词；必要时扩展 **路径规则** 或 **通用 OCR 词表**（费用与缓存记 `decisions_log`）。
- **验收**：`inspect` 中 **`unknown` 计数下降** 或可解释的保留项（如刻意 unknown）。

### M5 — 全链路 HTTP 快照

- **目标**：**浏览器或 curl** 在同一 `env` 下 POST zip，**`audit_result`** 与 M1–M4 的 bundle 预期一致。
- **手段**：`python scripts/serve_web.py` + `frontend`；超时 ≥60s。
- **验收**：记录一次 **`audit_id`、verdict、主要 `rule_violations` 列表** 作为基线；后续迭代做 diff。

---

## 5. 迭代记录表（模板，由 Integrator 每次跑后更新）

| 日期 | zip 版本 / 备注 | `unknown` 条数 | `business_license` 是否可用 | `audit_id` | `verdict` | 主要 `rule_violations`（rule_id） | 阻塞项（R/E/M/V） | 下一步 |
|------|-----------------|----------------|-----------------------------|------------|-----------|-----------------------------------|-------------------|--------|
| 2026-03-27 | `workspace/data/味之轩材料.zip`；同机同 env 对照（`inspect` + POST） | 15 | 是（1 条，非 stub） | `a3ab3618-5c63-45d7-941d-b02e903b0d84` | `fail` | `PLAN-3.2.1-1.1`, `PLAN-3.2-G3`, `PLAN-3.2.1-2.2`, `PLAN-3.2.1-3.1`, `PLAN-3.2.1-3.2`, `PLAN-3.2.1-3.3` | M、V（身份证正反同人合并与交易链/四流规则仍阻塞） | 先完成 F-RSN-009 + F-ETL-007/F-WEB-004 联调，再复跑 M5 作为新版基线 |

**单条材料深挖表**（可选，针对顽固 unknown）：

| 压缩包内相对路径 | `document_type` | stub? | hint 来源 | 备注 |
|------------------|-----------------|-------|-----------|------|
| | | | | |

---

## 6. 常用命令

```bash
# 仅 ETL 结构（与 API 内 ETL 一致）
python scripts/inspect_bundle_from_zip.py workspace/data/味之轩材料.zip

# 环境快照
python scripts/inspect_bundle_from_zip.py --env-only

# 带本地密钥的 API（与 inspect 同加载逻辑）
python scripts/serve_web.py
```

---

## 7. 维护

由 **Integrator** 在每次味之轩相关里程碑达成或环境变更（AK/方舟接入点/模型）后更新 **§5** 与本文档版本日期；重大契约或路由策略变更须 **追加 `decisions_log` D-xx**。

---

## 8. Feature 与 Agent 分发（`workspace/features.json`）

| 里程碑 | Feature ID | 模块 | `handoff_doc` | 说明 |
|--------|------------|------|----------------|------|
| M1 | **F-ETL-005** | etl | `feature_unit_handoff/F-ETL-005.md` | 入 VLM 前图像策略 |
| M2 | **F-ETL-006** | etl | `F-ETL-006.md` | 执照稳定；依赖 **F-ETL-005** |
| M4（ETL） | **F-ETL-007** | etl | `F-ETL-007.md` | Route 降 unknown；**勿**改 `zip_import` |
| M4（web） | **F-WEB-004** | web | `F-WEB-004.md` | `zip_import` 路径 hint |
| M3 | **F-RSN-009** | reasoning | `F-RSN-009.md` | 身份证两套图；依赖 **F-RSN-004、F-RSN-005** |
| M5 | **F-WEB-003** | web | `F-WEB-003.md` | HTTP 与 inspect 对照；依赖 **F-WEB-001** |

**索引**（并行顺序、提示词组合）：**`workspace/feature_unit_handoff/PHASE-WEIZHI-README.md`**。  
**by-feature 摘要**：**`docs/api/by-feature/F-ETL-005.md`** … **`F-WEB-003.md`**（含 **F-WEB-004**）。
