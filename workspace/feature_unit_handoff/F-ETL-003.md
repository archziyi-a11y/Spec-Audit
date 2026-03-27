# F-ETL-003 — 会话首条消息（全文复制）

你是 **Feature Unit**，**仅**负责 **`F-ETL-003`**，模块 **`etl`**。

## 硬约束（与 `enterprise-ai-workflow-template/prompts/feature-unit.prompt.md` 一致）

- 只在 `workspace/context_map.json` 中 **etl** 的 `owned_paths` 内改动：`src/specaudit/etl/**`、`tests/etl/**`
- 接口变更必须同步 `contract_docs/`（见 `features.json` 本条的 `quality_gates.contract_docs_sync`）
- 本会话内完成：实现、测试、文档增量、`docs/api/by-feature/F-ETL-003.md`
- 交付前执行 **模块级 Topology Gate** 并附证据（`reports/topology-gate-*.json` 等）

## 任务（唯一真源）

实现 **`workspace/docs/重构计划书.md` 阶段 0～3** 与 **`workspace/docs/补全计划书.md` §5 阶段 B 交付物第 1～2 条**中与 **ETL 编排**相关的部分：

1. **Route / Extract 两阶段**（或等价显式中间态），行为默认与线上一致；弱化「无 hint 默认 business_license」须与《补全计划书》§3.1 校准一致。
2. **策略表骨架**（YAML/JSON 可读配置）定义调用链顺序与阈值占位。
3. **缓存层**：避免对同一 payload 重复调用云 OCR（键：`sha256(payload)` + stage 等）。
4. **阿里云通用 OCR** 接入 **Route 层**（产品选型记 `decisions_log`）；**Extract 层**仍保持 **结构化 Recognize*** 优先于「用通用 OCR 全文代替专项字段」。
5. **不**在本条实现：包级深抽短路（**F-RSN-003**）；**不**在本条实现：财报 xlsx 专用解析（**F-ETL-004**）。

## 必读上下文（按顺序）

1. `workspace/features.json` → 搜索 **`F-ETL-003`**
2. `workspace/context_map.json` → **modules[etl]**
3. `workspace/docs/重构计划书.md` §2～§4（阶段 0～3）
4. `workspace/docs/补全计划书.md` §3、§5 阶段 B
5. `src/specaudit/etl/bundle.py` 及 `vlm_factory.py`、`cloud_ocr.py`、`classifier_factory.py`

## 文档产出

- 复制 `docs/api/FEATURE_UNIT_PROMPT.md`，将 **`{{FEATURE_ID}}`** 全部替换为 **`F-ETL-003`**，遵守 **一人一 Feature**。
- 新建或更新 **`docs/api/by-feature/F-ETL-003.md`**

## 交付报告模板（会话末输出）

- Feature ID: F-ETL-003
- 改动文件:
- 契约更新:
- 测试结果:
- Topology Gate: gate_decision / policy_version / decision_reason / artifacts 路径
- 风险与后续建议:
