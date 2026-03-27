# Feature Unit 分发包（与 `features.json` 对齐）

本目录提供 **可直接复制为 Cursor / Agent 会话首条消息** 的提示词，与 `workspace/features.json` 中 **待开工（`status: todo`）** 或 **增量迭代** 的条目一一对应。

## 用法

1. 打开 `features.json`，确认目标 **`id`** 与 **`status`**。
2. **（推荐）** 先读 **`docs/api/by-feature/{FEATURE_ID}.md`**（若已存在），再打开本目录 **`{FEATURE_ID}.md`**，**全文复制**到 Agent 会话。
3. 贴 `enterprise-ai-workflow-template/prompts/feature-unit.prompt.md`，将 **`[MODULE_ID]`** 换成 `features.json` 中的 `module_id`。
4. 将 `docs/api/FEATURE_UNIT_PROMPT.md` 中所有 **`{{FEATURE_ID}}`** 替换为本次 id。
5. 仓库根目录执行测试与 Topology Gate（见各 handoff / by-feature 文末）。

## 阶段 C 两轮分发（§3.4 + Reasoning 全量）

**索引**：[PHASE-C-README.md](PHASE-C-README.md)（第一轮 **F-RSN-004** 仅契约；第二轮 **F-RSN-005～008** 可并行实现）。

## 味之轩 ETL 全链路迭代（M1～M5）

**索引**：[PHASE-WEIZHI-README.md](PHASE-WEIZHI-README.md)（**F-ETL-005～007**、**F-WEB-004**、**F-RSN-009**、**F-WEB-003**，`todo`）；真源 **`workspace/docs/味之轩ETL全链路验收与迭代计划.md`**。

## 文件索引

| Feature ID | 文件 | 模块 | 依赖（建议顺序） |
|------------|------|------|------------------|
| F-ETL-003 | [F-ETL-003.md](F-ETL-003.md) | etl | F-ETL-002 已 done |
| F-ETL-004 | [F-ETL-004.md](F-ETL-004.md) | etl | 建议 F-ETL-003 合并后或与负责人协调 `bundle.py` 冲突 |
| F-ETL-005 | [F-ETL-005.md](F-ETL-005.md) | etl | 味之轩 M1；无硬依赖 |
| F-ETL-006 | [F-ETL-006.md](F-ETL-006.md) | etl | **F-ETL-005** |
| F-ETL-007 | [F-ETL-007.md](F-ETL-007.md) | etl | 味之轩 M4 Route；可与 006/WEB-004 并行 |
| F-RSN-003 | [F-RSN-003.md](F-RSN-003.md) | reasoning | F-RSN-002 已 done；与 F-ETL-003 接口对齐 |
| F-RSN-004 | [F-RSN-004.md](F-RSN-004.md) | reasoning（契约轮） | 无；**先于** F-RSN-005～008 |
| F-RSN-005 | [F-RSN-005.md](F-RSN-005.md) | reasoning | **F-RSN-004** done |
| F-RSN-006 | [F-RSN-006.md](F-RSN-006.md) | reasoning | **F-RSN-004** done |
| F-RSN-007 | [F-RSN-007.md](F-RSN-007.md) | reasoning | **F-RSN-004** + **F-ETL-004** |
| F-RSN-008 | [F-RSN-008.md](F-RSN-008.md) | reasoning | **F-RSN-004** done |
| F-RSN-009 | [F-RSN-009.md](F-RSN-009.md) | reasoning | 味之轩 M3；**F-RSN-004** + **F-RSN-005** |
| F-WEB-002 | [F-WEB-002.md](F-WEB-002.md) | web | ETL/Reasoning 相关增量就绪后 |
| F-WEB-003 | [F-WEB-003.md](F-WEB-003.md) | web | 味之轩 M5 基线；**F-WEB-001**；建议 M1～M4 后再 done |
| F-WEB-004 | [F-WEB-004.md](F-WEB-004.md) | web | 味之轩 M4 zip hint；可与 F-ETL-007 并行 |
| F-SKL-001 | [F-SKL-001.md](F-SKL-001.md) | openclaw_skill | 规范摘要：**[../docs/api/by-feature/F-SKL-001.md](../../docs/api/by-feature/F-SKL-001.md)**；D-POV-011 |
| F-SKL-002 | [F-SKL-002.md](F-SKL-002.md) | openclaw_skill | 规范摘要：**[../docs/api/by-feature/F-SKL-002.md](../../docs/api/by-feature/F-SKL-002.md)** |

## 计划书锚点

- 业务补全：`workspace/docs/补全计划书.md`
- 编排重构：`workspace/docs/重构计划书.md`
- 味之轩 ETL 迭代：`workspace/docs/味之轩ETL全链路验收与迭代计划.md`
